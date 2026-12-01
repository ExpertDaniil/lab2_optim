"""Синтетический календарь для варианта 13. Суммы поставок и спроса — в тоннах."""
from pathlib import Path
import json
import numpy as np

DATA = Path(__file__).resolve().parent / "data" / "variant13.json"


def generate():
    rng = np.random.default_rng(10018)
    receipts = np.array([[18, 16, 15], [13, 16, 14], [21, 18, 14], [12, 15, 14]])
    demand = np.array([[10, 12, 9, 8], [11, 10, 12, 13], [12, 9, 10, 12], [12, 13, 10, 11]])
    # Близкие маршруты имеют более низкий средний тариф.
    rates = np.array([[2, 4, 8, 6], [5, 2, 4, 8], [7, 6, 2, 3]])
    capacities = np.array([[11, 10, 12, 12], [14, 10, 14, 13], [13, 14, 12, 12]])
    return {
        "variant": 13, "seed": 10018,
        "receipts": (receipts + rng.integers(-1, 2, receipts.shape)).tolist(),
        "demand": (demand + rng.integers(-1, 2, demand.shape)).tolist(),
        "cost": (rates + rng.uniform(-0.35, 0.35, (4, 3, 4))).round(2).tolist(),
        "capacity": (capacities + rng.integers(-1, 2, (4, 3, 4))).tolist(),
        "stock_capacity": [22, 22, 22], "holding_cost": [0.6, 0.45, 0.35],
    }


if __name__ == "__main__":
    DATA.write_text(json.dumps(generate(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
