"""Сеть во времени. Положительный баланс означает поступление извне."""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import linprog


@dataclass(frozen=True)
class Arc:
    tail: str
    head: str
    kind: str
    cost: float
    capacity: float


def warehouse(t, i):
    return f"С{i+1}.{t+1}"


def shop(t, j):
    return f"М{j+1}.{t+1}"


def build(data, demand_factor=1.0):
    balance, arcs = {}, []
    for t, (receipts, demand) in enumerate(zip(data["receipts"], data["demand"], strict=True)):
        for j, amount in enumerate(demand):
            balance[shop(t, j)] = -amount * demand_factor
        for i, amount in enumerate(receipts):
            src = warehouse(t, i)
            balance[src] = amount
            for j, rate in enumerate(data["cost"][t][i]):
                arcs.append(Arc(src, shop(t, j), "перевозка", rate, data["capacity"][t][i][j]))
            last = t == len(data["demand"]) - 1
            dst = "Конец" if last else warehouse(t + 1, i)
            arcs.append(Arc(src, dst, "остаток" if last else "хранение",
                            0 if last else data["holding_cost"][i], data["stock_capacity"][i]))
    balance["Конец"] = -sum(balance.values())
    return balance, arcs


def solve(balance, arcs, verbose=False):
    nodes = {node: i for i, node in enumerate(balance)}
    matrix = np.zeros((len(nodes), len(arcs)))
    for k, a in enumerate(arcs):
        matrix[nodes[a.tail], k] = 1
        matrix[nodes[a.head], k] = -1
    return linprog([a.cost for a in arcs], A_eq=matrix, b_eq=list(balance.values()),
                   bounds=[(0, a.capacity) for a in arcs], method="highs-ds",
                   options={"presolve": True, "disp": verbose,
                            "primal_feasibility_tolerance": 1e-7, "dual_feasibility_tolerance": 1e-7})


def check(balance, arcs, flow, objective):
    """Подсчёт по списку дуг без матрицы ограничений и без объекта HiGHS."""
    rows = []
    for node, b in balance.items():
        outgoing = sum(x for a, x in zip(arcs, flow, strict=True) if a.tail == node)
        incoming = sum(x for a, x in zip(arcs, flow, strict=True) if a.head == node)
        rows.append((node, "баланс", abs(outgoing - incoming - b)))
    for a, x in zip(arcs, flow, strict=True):
        rows.append((f"{a.tail} → {a.head}", "границы", max(0.0, -x, x - a.capacity)))
    total = np.dot(flow, [a.cost for a in arcs])
    rows.append(("Стоимость", "цель", abs(total - objective)))
    return rows


def greedy(data, arcs):
    """Планируем по неделям, заполняя дешёвые маршруты в первую очередь."""
    index = {(a.tail, a.head): k for k, a in enumerate(arcs)}
    flow = np.zeros(len(arcs))
    stock = np.zeros(len(data["stock_capacity"]))
    for t, receipts in enumerate(data["receipts"]):
        stock += receipts
        need = np.array(data["demand"][t], dtype=float)
        routes = [(data["cost"][t][i][j], i, j) for i in range(len(stock)) for j in range(len(need))]
        for _, i, j in sorted(routes):
            k = index[warehouse(t, i), shop(t, j)]
            amount = min(stock[i], need[j], arcs[k].capacity)
            stock[i] -= amount
            need[j] -= amount
            flow[k] = amount
        if np.any(need > 1e-7) or np.any(stock > data["stock_capacity"]):
            raise ValueError(f"Жадный план недопустим на неделе {t+1}")
        for i, amount in enumerate(stock):
            dst = "Конец" if t == len(data["receipts"])-1 else warehouse(t+1, i)
            flow[index[warehouse(t, i), dst]] = amount
    return flow
