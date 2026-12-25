"""Divide and Conquer: Floyd-Warshall dengan pembagian rentang pivot."""

import array
import math


def floyd_warshall_divide_conquer(
    nodes: list[str],
    graph: dict[str, list[tuple[str, float]]],
    source: str,
    target: str,
    max_nodes: int = 250,
) -> dict:
    """Memproses pivot Floyd-Warshall secara rekursif.

    Pembagian rentang mengatur urutan pekerjaan, bukan mengubah kompleksitas:
    waktu O(V^3), memori O(V^2). Batas node mencegah proses terlalu berat.
    """
    n = len(nodes)
    if n > max_nodes:
        return {
            "result": None, "path": [], "states": 0, "recursion_depth": 0,
            "status": "SKIPPED_LIMIT", "optimal": None,
            "note": f"Dibatasi demi performa: {n} node melebihi batas {max_nodes}.",
        }
    if source not in nodes or target not in nodes:
        raise ValueError("Node asal atau tujuan tidak ditemukan pada sampel graf.")

    index = {node: i for i, node in enumerate(nodes)}
    start, finish = index[source], index[target]
    distance = [array.array("d", [math.inf]) * n for _ in range(n)]
    next_node = [array.array("i", [-1]) * n for _ in range(n)]

    for i in range(n):
        distance[i][i] = 0.0
        next_node[i][i] = i

    for node, neighbours in graph.items():
        i = index[node]
        for neighbour, cost in neighbours:
            j = index[neighbour]
            if cost < distance[i][j]:
                distance[i][j] = cost
                next_node[i][j] = j

    max_depth = 0
    pivots_done = 0

    def process_pivots(low: int, high: int, depth: int) -> None:
        nonlocal max_depth, pivots_done
        max_depth = max(max_depth, depth)
        if low >= high:
            return
        if high - low == 1:
            pivot = low
            pivot_row = distance[pivot]
            for i in range(n):
                to_pivot = distance[i][pivot]
                if math.isinf(to_pivot):
                    continue
                row = distance[i]
                next_row = next_node[i]
                for j in range(n):
                    from_pivot = pivot_row[j]
                    if math.isinf(from_pivot):
                        continue
                    candidate = to_pivot + from_pivot
                    if candidate < row[j]:
                        row[j] = candidate
                        next_row[j] = next_node[i][pivot]
            pivots_done += 1
            return

        middle = (low + high) // 2
        process_pivots(low, middle, depth + 1)
        process_pivots(middle, high, depth + 1)

    process_pivots(0, n, 1)

    cost = distance[start][finish]
    path = []
    if not math.isinf(cost):
        current = start
        path.append(nodes[current])
        steps = 0
        while current != finish and steps <= n:
            current = next_node[current][finish]
            if current < 0:
                path = []
                break
            path.append(nodes[current])
            steps += 1
        if current != finish:
            path = []

    return {
        "result": None if math.isinf(cost) else cost,
        "path": path,
        "states": pivots_done,
        "recursion_depth": max_depth,
        "status": "OK" if path else "UNREACHABLE",
        "optimal": True,
        "note": "Floyd-Warshall exact; waktu O(V^3), memori O(V^2).",
    }
