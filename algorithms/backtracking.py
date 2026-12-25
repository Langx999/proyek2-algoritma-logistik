"""Backtracking dengan Branch and Bound untuk masalah Knapsack."""

import bisect

from algorithms.knapsack_common import split_items


def knapsack_backtracking(items: list[dict], capacity: int, max_states: int = 10_000) -> dict:
    if capacity < 0:
        raise ValueError("Kapasitas harus >= 0.")

    mandatory, optional, base_weight, base_value = split_items(items, capacity)
    optional.sort(
        key=lambda item: float("inf") if item["weight"] == 0 else item["value"] / item["weight"],
        reverse=True,
    )

    n = len(optional)
    weights = [item["weight"] for item in optional]
    values = [item["value"] for item in optional]
    id_to_index = {item["id"]: i for i, item in enumerate(optional)}
    bits = [1 << i for i in range(n)]

    # Relasi barang yang harus ikut dan barang yang tidak boleh dipilih bersama.
    requires = [0] * n
    conflicts = [0] * n
    missing_required = []
    has_missing_dependency = [False] * n

    for i, item in enumerate(optional):
        partner = item.get("mandatory_partner_id", "")
        if partner:
            if partner in id_to_index:
                requires[i] |= bits[id_to_index[partner]]
            else:
                missing_required.append(f"{item['id']}->{partner}")
                has_missing_dependency[i] = True

        forbidden_partner = item.get("forbidden_partner_id", "")
        if forbidden_partner and forbidden_partner in id_to_index:
            j = id_to_index[forbidden_partner]
            conflicts[i] |= bits[j]
            conflicts[j] |= bits[i]

    # Tutup dependency secara transitif, termasuk konflik dari seluruh pasangan.
    closure = [0] * n
    closure_conflicts = [0] * n
    infeasible = [False] * n

    for root in range(n):
        mask = 0
        pending = [root]
        missing = False
        while pending:
            j = pending.pop()
            if mask & bits[j]:
                continue
            mask |= bits[j]
            missing = missing or has_missing_dependency[j]
            dependency_mask = requires[j]
            while dependency_mask:
                low_bit = dependency_mask & -dependency_mask
                pending.append(low_bit.bit_length() - 1)
                dependency_mask ^= low_bit

        closure[root] = mask
        conflict_mask = 0
        scan = mask
        while scan:
            low_bit = scan & -scan
            conflict_mask |= conflicts[low_bit.bit_length() - 1]
            scan ^= low_bit

        closure_conflicts[root] = conflict_mask
        infeasible[root] = bool(mask & conflict_mask) or missing

    prefix_weight = [0]
    prefix_value = [0.0]
    for weight, value in zip(weights, values):
        prefix_weight.append(prefix_weight[-1] + weight)
        prefix_value.append(prefix_value[-1] + value)

    def upper_bound(index: int, current_weight: int, current_value: float) -> float:
        room = capacity - current_weight
        if room <= 0 or index >= n:
            return current_value

        target_weight = prefix_weight[index] + room
        end = bisect.bisect_right(
            prefix_weight, target_weight, lo=index + 1, hi=n + 1
        ) - 1
        end = max(index, min(end, n))
        full_value = prefix_value[end] - prefix_value[index]
        used_weight = prefix_weight[end] - prefix_weight[index]
        bound = current_value + full_value

        if end < n and used_weight < room and weights[end] > 0:
            bound += (room - used_weight) * (values[end] / weights[end])
        return bound

    best_value = base_value
    best_weight = base_weight
    best_mask = 0
    # State: index, berat, nilai, barang terpilih, barang terblokir, barang ditolak.
    stack = [(0, base_weight, base_value, 0, 0, 0)]
    states = 0
    complete = True

    while stack:
        if states >= max_states:
            complete = False
            break

        index, current_weight, current_value, selected_mask, blocked_mask, excluded_mask = stack.pop()
        states += 1

        if current_value > best_value + 1e-12:
            best_value = current_value
            best_weight = current_weight
            best_mask = selected_mask

        if index >= n:
            continue
        if upper_bound(index, current_weight, current_value) <= best_value + 1e-12:
            continue

        bit = bits[index]
        if (selected_mask | blocked_mask | excluded_mask) & bit:
            stack.append((index + 1, current_weight, current_value,
                          selected_mask, blocked_mask, excluded_mask))
            continue

        # Cabang pertama: barang saat ini tidak dipilih.
        stack.append((index + 1, current_weight, current_value,
                      selected_mask, blocked_mask, excluded_mask | bit))

        # Cabang kedua: pilih barang dan semua dependency wajibnya.
        add_mask = closure[index]
        if not infeasible[index] and not (add_mask & (blocked_mask | excluded_mask)):
            new_selected = selected_mask | add_mask
            new_blocked = blocked_mask | closure_conflicts[index]
            if not (new_selected & new_blocked):
                delta_mask = add_mask & ~selected_mask
                add_weight = 0
                add_value = 0.0
                scan = delta_mask
                while scan:
                    low_bit = scan & -scan
                    j = low_bit.bit_length() - 1
                    add_weight += weights[j]
                    add_value += values[j]
                    scan ^= low_bit

                new_weight = current_weight + add_weight
                if new_weight <= capacity:
                    stack.append((index + 1, new_weight, current_value + add_value,
                                  new_selected, new_blocked, excluded_mask))

    chosen = list(mandatory)
    for i, item in enumerate(optional):
        if (best_mask >> i) & 1:
            chosen.append(item)

    constraint_note = (
        "Dependency mandatory_partner_id dan konflik forbidden_partner_id diproses."
        if any(item.get("mandatory_partner_id") or item.get("forbidden_partner_id") for item in optional)
        else "Tidak ada relasi pasangan mandatory/forbidden pada sampel ini."
    )
    if missing_required:
        constraint_note += " Referensi pasangan tidak ditemukan: " + ", ".join(missing_required[:5])

    return {
        "result": best_value,
        "total_weight_kg_rounded_up": best_weight,
        "selected_item_ids": [item["id"] for item in chosen],
        "selected_count": len(chosen),
        "states": states,
        "recursion_depth": 0,
        "status": "OPTIMAL" if complete else "STATE_LIMIT_REACHED",
        "optimal": complete,
        "note": (
            ("Pencarian selesai; solusi optimal terbukti. " if complete else
             f"Batas {max_states} state tercapai; solusi terbaik sementara. ")
            + constraint_note
        ),
    }
