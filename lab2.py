"""Расчёт ЛР № 2. Запуск: python lab2.py"""
import csv
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

from model import build, check, greedy, solve
from network_plot import draw_week

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
TOL = 1e-7


def save(filename, header, rows):
    with (OUT / filename).open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def calculate():
    data = json.loads((ROOT / "data" / "variant13.json").read_text(encoding="utf-8"))
    flows, checks, summary, sensitivity = [], [], [], []
    experiments = [
        ("Базовый", 1, 1),
        ("Перегрузка", 1, 0.8),
        ("Отказ дуги", 1, 0),
        ("Рост спроса", 1.2, 1),
        ("Стрессовый", 1.2, 0),
    ]
    status = {0: "optimal", 1: "limit", 2: "infeasible", 3: "unbounded", 4: "solver error"}
    busiest = None

    def validate(name, balance, arcs, flow, total):
        rows = check(balance, arcs, flow, total)
        checks.extend((name, *row, row[2] <= TOL) for row in rows)
        if any(not np.isfinite(err) or err > TOL for _, _, err in rows):
            raise ValueError(f"{name}: независимая проверка не пройдена")

    for name, demand_factor, capacity_factor in experiments:
        balance, arcs = build(data, demand_factor)
        if capacity_factor != 1:
            a = arcs[busiest]
            arcs[busiest] = replace(a, capacity=a.capacity * capacity_factor)
        print(f"\n=== {name} ===", flush=True)
        result = solve(balance, arcs, verbose=True)
        print(result.message, flush=True)
        supply = sum(sum(period) for period in data["receipts"])
        demand = demand_factor * sum(sum(period) for period in data["demand"])
        summary.append((name, status[result.status], supply, demand, max(demand-supply, 0),
                        result.fun if result.success else ""))
        if result.status == 2:
            if busiest is None:
                raise ValueError("Базовый план недопустим: определить наиболее загруженную дугу невозможно")
            continue
        if not result.success:
            raise RuntimeError(f"{name}: {result.message}")
        validate(name, balance, arcs, result.x, result.fun)
        for a, x, marginal in zip(arcs, result.x, result.upper.marginals, strict=True):
            flows.append((name, a.tail, a.head, a.kind, x, a.capacity, a.cost, a.cost*x,
                          bool(abs(a.capacity-x) <= TOL), marginal))
        if name == "Базовый":
            busiest = int(np.argmax(result.x))
            for week in range(len(data["receipts"])):
                draw_week(data, arcs, result.x, week, OUT / f"week{week+1}.svg")
            for k, a in enumerate(arcs):
                if abs(result.x[k] - a.capacity) > TOL:
                    continue
                enlarged = arcs.copy()
                enlarged[k] = replace(a, capacity=a.capacity + 0.01)
                probe = solve(balance, enlarged)
                if not probe.success:
                    raise RuntimeError(probe.message)
                sensitivity.append((a.tail, a.head, result.upper.marginals[k],
                                    0.01*result.upper.marginals[k], probe.fun-result.fun))
            heuristic = greedy(data, arcs)
            cost = sum(a.cost*x for a, x in zip(arcs, heuristic, strict=True))
            validate("Жадный план", balance, arcs, heuristic, cost)
            save("greedy.csv", ["откуда", "куда", "поток", "ставка", "стоимость"],
                 [(a.tail, a.head, x, a.cost, a.cost*x) for a, x in zip(arcs, heuristic, strict=True)])
            save("comparison.csv", ["оптимум", "жадный_план", "разность", "зазор_проц"],
                 [(result.fun, cost, cost-result.fun, 100*(cost-result.fun)/result.fun)])
    save("flows.csv", ["сценарий", "откуда", "куда", "тип", "поток", "ёмкость", "ставка",
                       "стоимость", "насыщена", "производная_по_ёмкости"], flows)
    save("verification.csv", ["сценарий", "объект", "проверка", "отклонение", "пройдена"], checks)
    save("scenarios.csv", ["сценарий", "статус", "поставки", "спрос", "общий_дефицит", "затраты"], summary)
    save("sensitivity.csv", ["откуда", "куда", "производная", "прогноз_при_плюс_0.01", "факт"], sensitivity)


if __name__ == "__main__":
    if sys.argv[1:] == ["--worker"]:
        calculate()
    elif sys.argv[1:]:
        sys.exit("Запуск: python lab2.py")
    else:
        OUT.mkdir(exist_ok=True)
        with (OUT / "highs.log").open("w", encoding="utf-8") as log:
            proc = subprocess.run([sys.executable, "-X", "utf8", str(Path(__file__).resolve()), "--worker"],
                                  stdout=log, stderr=subprocess.STDOUT)
        if proc.returncode:
            sys.exit("Ошибка расчёта. Подробности в results/highs.log")
        print((OUT / "scenarios.csv").read_text(encoding="utf-8-sig").strip())
