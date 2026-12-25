"""Fungsi bersama untuk algoritma pemilihan barang (Knapsack)."""


def split_items(items: list[dict], capacity: int):
    mandatory = []
    optional = []

    for item in items:
        if item["forbidden"]:
            continue
        if item["mandatory"]:
            mandatory.append(item)
        elif item["value"] > 0:
            optional.append(item)

    base_weight = sum(item["weight"] for item in mandatory)
    base_value = sum(item["value"] for item in mandatory)
    if base_weight > capacity:
        raise ValueError("Total berat barang wajib melebihi kapasitas truk.")

    return mandatory, optional, base_weight, base_value
