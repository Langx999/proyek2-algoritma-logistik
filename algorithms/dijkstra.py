"""Algoritma Greedy: Dijkstra untuk mencari rute termurah."""

import heapq
import math


def dijkstra(graph: dict[str, list[tuple[str, float]]], source: str, target: str) -> dict:
    if source not in graph or target not in graph:
        raise ValueError("Node asal atau tujuan tidak ditemukan pada sampel graf.")

    distance = {node: math.inf for node in graph}
    parent = {source: None}
    distance[source] = 0.0
    queue = [(0.0, source)]
    visited = 0

    while queue:
        current_cost, node = heapq.heappop(queue)
        if current_cost != distance[node]:
            continue

        visited += 1
        if node == target:
            break

        for neighbour, edge_cost in graph[node]:
            new_cost = current_cost + edge_cost
            if new_cost < distance[neighbour]:
                distance[neighbour] = new_cost
                parent[neighbour] = node
                heapq.heappush(queue, (new_cost, neighbour))

    path = []
    if not math.isinf(distance[target]):
        current = target
        while current is not None:
            path.append(current)
            current = parent.get(current)
        path.reverse()

    return {
        "result": None if math.isinf(distance[target]) else distance[target],
        "path": path,
        "states": visited,
        "recursion_depth": 0,
        "status": "OK" if path else "UNREACHABLE",
        "optimal": True,
        "note": "Dijkstra menghasilkan rute optimal jika semua bobot edge >= 0.",
    }
