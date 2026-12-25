"""Dynamic Programming: penyelesaian masalah 0/1 Knapsack."""

import array

from algorithms.knapsack_common import split_items


def knapsack_dynamic_programming(items: list[dict], capacity: int) -> dict:
    if capacity < 0:
        raise ValueError("Kapasitas harus >= 0.")

    mandatory, optional, base_weight, base_value = split_items(items, capacity)
    remaining = capacity - base_weight
    item_count = len(optional)

    # Nilai DP hanya memakai satu baris (O(W)); keputusan disimpan per barang
    # sebagai byte agar barang terpilih dapat ditelusuri kembali.
    dp = array.array("d", [0.0]) * (remaining + 1)
    decisions = [bytearray(remaining + 1) for _ in range(item_count)]

    for i, item in enumerate(optional):
        weight = item["weight"]
        value = item["value"]
        if weight > remaining:
            continue

        decision_row = decisions[i]
        for current_capacity in range(remaining, weight - 1, -1):
            candidate = dp[current_capacity - weight] + value
            if candidate > dp[current_capacity] + 1e-12:
                dp[current_capacity] = candidate
                decision_row[current_capacity] = 1

    selected = list(mandatory)
    current_capacity = remaining
    for i in range(item_count - 1, -1, -1):
        if decisions[i][current_capacity]:
            item = optional[i]
            selected.append(item)
            current_capacity -= item["weight"]

    return {
        "result": base_value + dp[remaining],
        "total_weight_kg_rounded_up": sum(item["weight"] for item in selected),
        "selected_item_ids": [item["id"] for item in selected],
        "selected_count": len(selected),
        "states": item_count * (remaining + 1),
        "recursion_depth": 0,
        "status": "OK",
        "optimal": True,
        "note": (
            "DP 1D digunakan untuk menghemat memori nilai menjadi O(W); "
            "catatan keputusan memakai O(NW) byte. Flag mandatory/forbidden "
            "diproses; relasi pasangan hanya diproses oleh Backtracking."
        ),
    }
