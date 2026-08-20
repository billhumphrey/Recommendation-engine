from pydantic import BaseModel


class ExperimentCreate(BaseModel):
    name: str
    variant_a_name: str = "A"
    variant_b_name: str = "B"


class ExperimentOut(BaseModel):
    id: str
    name: str
    variant_a_name: str
    variant_b_name: str
    is_active: bool


class ExperimentResults(BaseModel):
    experiment_id: str
    variant: str
    users: int
    impressions: int
    clicks: int
    conversions: int
    ctr: float
    conversion_rate: float
