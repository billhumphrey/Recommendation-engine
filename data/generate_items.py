"""
Generates a catalog of realistic sample items (courses, in this instance)
for the recommendation engine to operate on. Deterministic (seeded) so
runs are reproducible for evaluation/benchmarking.

Usage:
    python data/generate_items.py --count 1000 --out data/items.json
"""
import argparse
import json
import random
import uuid
from datetime import datetime, timedelta, timezone

CATEGORIES = {
    "Software Engineering": ["python", "javascript", "backend", "apis", "microservices", "git", "testing"],
    "Data Science": ["pandas", "statistics", "sql", "visualization", "jupyter", "data-cleaning"],
    "Machine Learning": ["scikit-learn", "pytorch", "nlp", "computer-vision", "mlops", "deep-learning"],
    "Cloud & DevOps": ["aws", "docker", "kubernetes", "ci-cd", "terraform", "monitoring"],
    "Web Development": ["react", "nextjs", "css", "typescript", "html", "accessibility"],
    "Mobile Development": ["swift", "kotlin", "flutter", "react-native", "ios", "android"],
    "Cybersecurity": ["network-security", "penetration-testing", "cryptography", "owasp"],
    "Product Management": ["roadmapping", "agile", "user-research", "stakeholders"],
    "UX/UI Design": ["figma", "wireframes", "prototyping", "usability", "design-systems"],
    "Business & Finance": ["excel", "accounting", "valuation", "financial-modeling"],
}

LEVELS = ["Beginner", "Intermediate", "Advanced"]
FORMATS = ["self-paced course", "cohort-based bootcamp", "hands-on workshop", "video series", "project-based track"]

TITLE_TEMPLATES = [
    "{level} {topic} {fmt}",
    "Mastering {topic}: A {level} Guide",
    "{topic} for {level}s",
    "Complete {topic} {fmt}",
    "Hands-On {topic}: {level} Edition",
]


def generate_items(count: int, seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    items = []
    now = datetime.now(timezone.utc)

    for _ in range(count):
        category = rng.choice(list(CATEGORIES.keys()))
        topic_tags = CATEGORIES[category]
        main_tag = rng.choice(topic_tags)
        level = rng.choice(LEVELS)
        fmt = rng.choice(FORMATS)
        template = rng.choice(TITLE_TEMPLATES)
        topic_display = main_tag.replace("-", " ").title()

        title = template.format(level=level, topic=topic_display, fmt=fmt)
        tags = rng.sample(topic_tags, k=min(3, len(topic_tags))) + [level.lower()]
        description = (
            f"A {fmt} covering {', '.join(tags[:-1])} for {level.lower()} learners. "
            f"Focused on practical, real-world {category.lower()} skills."
        )
        popularity = round(rng.paretovariate(1.5) * 3, 2)  # long-tail popularity distribution
        popularity = min(popularity, 100.0)
        created_days_ago = rng.randint(0, 730)

        items.append({
            "id": str(uuid.uuid4()),
            "title": title,
            "description": description,
            "category": category,
            "tags": ",".join(tags),
            "popularity": popularity,
            "created_at": (now - timedelta(days=created_days_ago)).isoformat(),
        })

    return items


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=1000)
    parser.add_argument("--out", type=str, default="data/items.json")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    items = generate_items(args.count, seed=args.seed)
    with open(args.out, "w") as f:
        json.dump(items, f, indent=2)
    print(f"Wrote {len(items)} items to {args.out}")
