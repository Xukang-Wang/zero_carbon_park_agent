"""Reproducible physically-coupled operations dataset & unified SQLite builder."""
from scripts.build_park_database import build_database


def generate(seed: int = 42):
    info = build_database(seed=seed, total_days=90, write_operations_json=True)
    print(f"Generated {info['total_hours']}h unified DB ({info['db_path']}) and {info['exported_hours']}h operations.json")
    return info


if __name__ == "__main__":
    generate()
