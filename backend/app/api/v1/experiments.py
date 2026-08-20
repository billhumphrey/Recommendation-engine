"""
Minimal A/B testing: deterministic (hash-based) variant assignment so the
same user always lands in the same bucket, plus a results endpoint that
aggregates real impression/click/conversion counters (spec section 14).
"""
import hashlib
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.experiment import Experiment, ExperimentAssignment
from app.models.user import User
from app.schemas.experiment import ExperimentCreate, ExperimentOut, ExperimentResults
from app.services.auth_dependency import get_current_user

router = APIRouter(prefix="/api/v1/experiments", tags=["experiments"])


def _assign_variant(experiment: Experiment, user_id: str) -> str:
    digest = hashlib.sha256(f"{experiment.id}:{user_id}".encode()).hexdigest()
    bucket = int(digest[:8], 16) % 2
    return experiment.variant_a_name if bucket == 0 else experiment.variant_b_name


@router.post("", response_model=ExperimentOut, status_code=201)
def create_experiment(payload: ExperimentCreate, db: Session = Depends(get_db)):
    exp = Experiment(id=str(uuid.uuid4()), name=payload.name,
                      variant_a_name=payload.variant_a_name, variant_b_name=payload.variant_b_name)
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return exp


@router.post("/{experiment_id}/assign")
def assign(experiment_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if experiment is None:
        raise HTTPException(status_code=404, detail="Experiment not found")

    assignment = db.query(ExperimentAssignment).filter(
        ExperimentAssignment.experiment_id == experiment_id,
        ExperimentAssignment.user_id == current_user.id,
    ).first()
    if assignment is None:
        variant = _assign_variant(experiment, current_user.id)
        assignment = ExperimentAssignment(
            id=str(uuid.uuid4()), experiment_id=experiment_id, user_id=current_user.id, variant=variant,
        )
        db.add(assignment)
    assignment.impressions += 1
    db.commit()
    return {"variant": assignment.variant}


@router.post("/{experiment_id}/track")
def track(experiment_id: str, event: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if event not in ("click", "conversion"):
        raise HTTPException(status_code=400, detail="event must be 'click' or 'conversion'")
    assignment = db.query(ExperimentAssignment).filter(
        ExperimentAssignment.experiment_id == experiment_id,
        ExperimentAssignment.user_id == current_user.id,
    ).first()
    if assignment is None:
        raise HTTPException(status_code=404, detail="User not assigned to this experiment")
    if event == "click":
        assignment.clicks += 1
    else:
        assignment.conversions += 1
    db.commit()
    return {"status": "tracked"}


@router.get("/{experiment_id}/results", response_model=list[ExperimentResults])
def results(experiment_id: str, db: Session = Depends(get_db)):
    rows = (
        db.query(
            ExperimentAssignment.variant,
            func.count(ExperimentAssignment.id),
            func.sum(ExperimentAssignment.impressions),
            func.sum(ExperimentAssignment.clicks),
            func.sum(ExperimentAssignment.conversions),
        )
        .filter(ExperimentAssignment.experiment_id == experiment_id)
        .group_by(ExperimentAssignment.variant)
        .all()
    )
    output = []
    for variant, users, impressions, clicks, conversions in rows:
        impressions = impressions or 0
        clicks = clicks or 0
        conversions = conversions or 0
        output.append(ExperimentResults(
            experiment_id=experiment_id,
            variant=variant,
            users=users,
            impressions=impressions,
            clicks=clicks,
            conversions=conversions,
            ctr=round(clicks / impressions, 4) if impressions else 0.0,
            conversion_rate=round(conversions / impressions, 4) if impressions else 0.0,
        ))
    return output
