#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Proyek 2 Algoritma - Perutean dan Alokasi Bantuan.

CSV dibaca berdasarkan nama kolom (alias umum didukung). NumPy bersifat opsional
untuk mempercepat DP ukuran besar; tanpa NumPy tersedia implementasi fallback Python.
"""
from __future__ import annotations

import argparse
import array
import bisect
import csv
import gc
import heapq
from collections import deque
import json
import math
import re
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Any, Callable

INF = float("inf")


def norm_key(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text).strip().lower())


def read_csv_rows(path: str | Path) -> tuple[list[dict[str, str]], list[str]]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {p}")
    with p.open("r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(f, dialect=dialect)
        if not reader.fieldnames:
            raise ValueError(f"CSV tidak memiliki header: {p}")
        rows = [dict(row) for row in reader]
        return rows, list(reader.fieldnames)


def find_column(columns: list[str], aliases: tuple[str, ...], description: str) -> str:
    by_norm = {norm_key(c): c for c in columns}
    for alias in aliases:
        if norm_key(alias) in by_norm:
            return by_norm[norm_key(alias)]
    raise ValueError(
        f"Kolom untuk {description} tidak ditemukan. Header tersedia: {columns}. "
        f"Nama kolom yang didukung: {', '.join(aliases)}"
    )


def read_nodes(path: str | Path) -> tuple[list[dict[str, str]], str]:
    rows, cols = read_csv_rows(path)
    id_col = find_column(cols, ("node_id", "id", "nodeid", "kode_node"), "ID simpul")
    clean = [r for r in rows if r.get(id_col) not in (None, "")]
    if not clean:
        raise ValueError("Dataset simpul kosong.")
    return clean, id_col


def read_edges(path: str | Path) -> tuple[list[dict[str, str]], str, str, str]:
    rows, cols = read_csv_rows(path)
    u_col = find_column(cols, ("u", "source", "src", "from", "node_u", "start_id"), "simpul asal edge")
    v_col = find_column(cols, ("v", "target", "dst", "to", "node_v", "end_id"), "simpul tujuan edge")
    c_col = find_column(cols, ("cost", "weight", "distance", "edge_cost", "biaya"), "cost edge")
    return rows, u_col, v_col, c_col


def read_items(path: str | Path) -> tuple[list[dict[str, str]], dict[str, str]]:
    rows, cols = read_csv_rows(path)
    weight_col = find_column(cols, ("weight_kg", "weight", "berat_kg", "berat"), "berat barang")
    value_col = find_column(cols, ("urgency_value", "urgency_val", "urgency", "value", "nilai_urgensi"), "nilai urgensi")
    item_id_col = next((c for c in cols if norm_key(c) in {"itemid", "id", "kodebarang", "itemcode"}), "__row_number__")
    mandatory_col = next((c for c in cols if norm_key(c) in {"mandatory", "ismandatory", "mustinclude", "wajib"}), "")
    forbidden_col = next((c for c in cols if norm_key(c) in {"forbidden", "isforbidden", "prohibited", "dilarang"}), "")
    mandatory_partner_col = next((c for c in cols if norm_key(c) in {"mandatorypartnerid", "mandatorypartner", "requiredpartnerid"}), "")
    forbidden_partner_col = next((c for c in cols if norm_key(c) in {"forbiddenpartnerid", "forbiddenpartner", "conflictingpartnerid"}), "")
    metadata = {
        "weight": weight_col,
        "value": value_col,
        "id": item_id_col,
        "mandatory": mandatory_col,
        "forbidden": forbidden_col,
        "mandatory_partner": mandatory_partner_col,
        "forbidden_partner": forbidden_partner_col,
    }
    return rows, metadata


def as_float(value: Any, field: str) -> float:
    try:
        number = float(str(value).strip().replace(",", "."))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Nilai {field} tidak valid: {value!r}") from exc
    if not math.isfinite(number):
        raise ValueError(f"Nilai {field} harus finite: {value!r}")
    return number


def as_bool(value: Any) -> bool:
    return norm_key(str(value)) in {"1", "true", "yes", "y", "ya", "wajib", "mandatory", "forbidden", "dilarang"}


def prepare_items(rows: list[dict[str, str]], meta: dict[str, str], limit: int) -> list[dict[str, Any]]:
    prepared: list[dict[str, Any]] = []
    for index, row in enumerate(rows[:limit], start=1):
        weight_raw = as_float(row.get(meta["weight"]), meta["weight"])
        value = as_float(row.get(meta["value"]), meta["value"])
        if weight_raw < 0:
            raise ValueError(f"Berat barang harus >= 0 (baris {index}).")
        # DP memakai kapasitas kg integer; pembulatan ke atas tidak pernah
        # membuat berat hasil melampaui kapasitas sesungguhnya.
        weight = math.ceil(weight_raw - 1e-12)
        item_id = row.get(meta["id"], "") if meta["id"] != "__row_number__" else str(index)
        item_id = item_id or str(index)
        mandatory = as_bool(row.get(meta["mandatory"], "")) if meta["mandatory"] else False
        forbidden = as_bool(row.get(meta["forbidden"], "")) if meta["forbidden"] else False
        mandatory_partner_id = str(row.get(meta["mandatory_partner"], "") or "").strip() if meta["mandatory_partner"] else ""
        forbidden_partner_id = str(row.get(meta["forbidden_partner"], "") or "").strip() if meta["forbidden_partner"] else ""
        if mandatory_partner_id in {"", "0", "0.0", "None"}:
            mandatory_partner_id = ""
        if forbidden_partner_id in {"", "0", "0.0", "None"}:
            forbidden_partner_id = ""
        if mandatory and forbidden:
            raise ValueError(f"Barang {item_id} ditandai mandatory sekaligus forbidden.")
        prepared.append({
            "id": str(item_id),
            "weight": int(weight),
            "value": float(value),
            "mandatory": mandatory,
            "forbidden": forbidden,
            "mandatory_partner_id": mandatory_partner_id,
            "forbidden_partner_id": forbidden_partner_id,
        })
    return prepared


def build_graph(
    nodes_rows: list[dict[str, str]], node_id_col: str,
    edge_rows: list[dict[str, str]], u_col: str, v_col: str, cost_col: str,
    node_limit: int, edge_limit: int | None, directed: bool,
) -> tuple[list[str], dict[str, list[tuple[str, float]]]]:
    selected_rows = nodes_rows[:node_limit]
    node_ids = [str(r[node_id_col]).strip() for r in selected_rows]
    allowed = set(node_ids)
    graph: dict[str, list[tuple[str, float]]] = {node: [] for node in node_ids}
    used = 0
    for row in edge_rows:
        u = str(row.get(u_col, "")).strip()
        v = str(row.get(v_col, "")).strip()
        if u not in allowed or v not in allowed:
            continue
        cost = as_float(row.get(cost_col), cost_col)
        if cost < 0:
            raise ValueError("Dijkstra dan Floyd-Warshall pada proyek ini mensyaratkan cost >= 0.")
        graph[u].append((v, cost))
        if not directed:
            graph[v].append((u, cost))
        used += 1
        if edge_limit is not None and used >= edge_limit:
            break
    return node_ids, graph


def reconstruct_path(parent: dict[str, str | None], source: str, target: str) -> list[str]:
    if target not in parent:
        return []
    path: list[str] = []
    current: str | None = target
    while current is not None:
        path.append(current)
        if current == source:
            break
        current = parent.get(current)
    if not path or path[-1] != source:
        return []
    path.reverse()
    return path


def dijkstra_greedy(graph: dict[str, list[tuple[str, float]]], source: str, target: str) -> dict[str, Any]:
    if source not in graph or target not in graph:
        raise ValueError(f"Source {source!r} atau target {target!r} tidak ada di dataset simpul.")
    dist = {node: INF for node in graph}
    parent: dict[str, str | None] = {source: None}
    dist[source] = 0.0
    heap: list[tuple[float, str]] = [(0.0, source)]
    settled = 0
    while heap:
        current_dist, u = heapq.heappop(heap)
        if current_dist != dist[u]:
            continue
        settled += 1
        if u == target:
            break
        for v, cost in graph[u]:
            candidate = current_dist + cost
            if candidate < dist[v]:
                dist[v] = candidate
                parent[v] = u
                heapq.heappush(heap, (candidate, v))
    path = reconstruct_path(parent, source, target)
    cost = dist[target]
    return {
        "result": None if math.isinf(cost) else cost,
        "path": path,
        "recursion_depth": 0,
        "states": settled,
        "status": "OK" if path else "UNREACHABLE",
        "optimal": True,
        "note": "Dijkstra optimal untuk semua edge dengan cost nonnegatif.",
    }


def divide_conquer_floyd(
    nodes: list[str], graph: dict[str, list[tuple[str, float]]], source: str,
    target: str, max_nodes: int,
) -> dict[str, Any]:
    """Floyd-Warshall dengan himpunan simpul perantara dibagi secara rekursif.

    Pembagian rekursif mengatur pivot menjadi dua rentang; tiap rentang diproses
    berurutan pada matriks jarak yang sama. Hasil tetap exact seperti Floyd-Warshall,
    tetapi kompleksitasnya tetap O(V^3), bukan percepatan asimtotik.
    """
    n = len(nodes)
    if n > max_nodes:
        return {
            "result": None, "path": [], "recursion_depth": 0, "states": 0,
            "status": "SKIPPED_LIMIT",
            "optimal": None,
            "note": f"Dilewati oleh pengaman: {n} node > --dc-max-nodes {max_nodes}; O(V^3) terlalu mahal.",
        }
    if source not in nodes or target not in nodes:
        raise ValueError(f"Source {source!r} atau target {target!r} tidak ada di dataset simpul.")
    index = {node: i for i, node in enumerate(nodes)}
    s, t = index[source], index[target]
    dist = [array.array("d", [INF]) * n for _ in range(n)]
    nxt = [array.array("i", [-1]) * n for _ in range(n)]
    for i in range(n):
        dist[i][i] = 0.0
        nxt[i][i] = i
    for u, neighbours in graph.items():
        i = index[u]
        for v, cost in neighbours:
            j = index[v]
            if cost < dist[i][j]:
                dist[i][j] = cost
                nxt[i][j] = j

    max_depth = 0
    pivots_processed = 0

    def process(lo: int, hi: int, depth: int) -> None:
        nonlocal max_depth, pivots_processed
        max_depth = max(max_depth, depth)
        if lo >= hi:
            return
        if hi - lo == 1:
            k = lo
            row_k = dist[k]
            next_row_k = nxt[k]
            for i in range(n):
                dik = dist[i][k]
                if math.isinf(dik):
                    continue
                row_i = dist[i]
                next_row_i = nxt[i]
                for j in range(n):
                    dkj = row_k[j]
                    if math.isinf(dkj):
                        continue
                    candidate = dik + dkj
                    if candidate < row_i[j]:
                        row_i[j] = candidate
                        next_row_i[j] = next_row_i[k]
            pivots_processed += 1
            return
        mid = (lo + hi) // 2
        process(lo, mid, depth + 1)
        process(mid, hi, depth + 1)

    process(0, n, 1)
    cost = dist[s][t]
    path: list[str] = []
    if not math.isinf(cost):
        current = s
        path.append(nodes[current])
        guard = 0
        while current != t and guard <= n:
            current = nxt[current][t]
            if current < 0:
                path = []
                break
            path.append(nodes[current])
            guard += 1
        if current != t:
            path = []
    return {
        "result": None if math.isinf(cost) else cost,
        "path": path,
        "recursion_depth": max_depth,
        "states": pivots_processed,
        "status": "OK" if path else "UNREACHABLE",
        "optimal": True,
        "note": "Exact untuk cost nonnegatif; waktu O(V^3), memori O(V^2).",
    }


def split_knapsack_items(items: list[dict[str, Any]], capacity: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]], int, float]:
    mandatory: list[dict[str, Any]] = []
    optional: list[dict[str, Any]] = []
    for item in items:
        if item["forbidden"]:
            continue
        if item["mandatory"]:
            mandatory.append(item)
        elif item["value"] > 0:
            optional.append(item)
    base_weight = sum(x["weight"] for x in mandatory)
    base_value = sum(x["value"] for x in mandatory)
    if base_weight > capacity:
        raise ValueError("Total berat barang mandatory melebihi kapasitas truk.")
    return mandatory, optional, base_weight, base_value


def knapsack_dynamic_programming(items: list[dict[str, Any]], capacity: int, full_table_limit: int = 250_000) -> dict[str, Any]:
    """0/1 Knapsack DP; tabel 2D untuk ukuran kecil, kompresi 1D untuk ukuran besar."""
    if capacity < 0:
        raise ValueError("Kapasitas W harus >= 0.")
    mandatory, optional, base_weight, base_value = split_knapsack_items(items, capacity)
    remaining = capacity - base_weight
    n = len(optional)
    selected: list[dict[str, Any]] = list(mandatory)
    cells = n * (remaining + 1)

    if cells <= full_table_limit:
        # Bentuk eksplisit (N+1) x (W+1), sesuai rumus pada lembar tugas.
        dp = [[0.0] * (remaining + 1) for _ in range(n + 1)]
        for i, item in enumerate(optional, start=1):
            w, val = item["weight"], item["value"]
            previous = dp[i - 1]
            current = dp[i]
            for cap in range(remaining + 1):
                current[cap] = previous[cap]
                if w <= cap:
                    candidate = previous[cap - w] + val
                    if candidate > current[cap]:
                        current[cap] = candidate
        cap = remaining
        picked: list[dict[str, Any]] = []
        for i in range(n, 0, -1):
            if dp[i][cap] > dp[i - 1][cap] + 1e-12:
                item = optional[i - 1]
                picked.append(item)
                cap -= item["weight"]
        selected.extend(picked)
        best_optional_value = dp[n][remaining]
        mode = "tabel_2d"
        memory_note = "Tabel DP penuh O(NW), sesuai spesifikasi tugas untuk data kecil/sedang."
    else:
        # Kompresi baris DP menjadi O(W); keputusan per item disimpan sebagai
        # byte agar solusi dapat direkonstruksi. Jika NumPy tersedia, pembaruan
        # setiap baris dijalankan dalam kode C agar ukuran ekstrem lebih cepat.
        decisions = [bytearray(remaining + 1) for _ in range(n)]
        try:
            import numpy as np  # optional accelerator
            dp = np.zeros(remaining + 1, dtype=np.float64)
            for i, item in enumerate(optional):
                w, val = item["weight"], item["value"]
                if w > remaining:
                    continue
                candidate = dp[:-w] + val
                target = dp[w:]
                improved = candidate > target + 1e-12
                if improved.any():
                    target[improved] = candidate[improved]
                decisions[i][w:] = improved.astype(np.uint8, copy=False).tobytes()
            best_optional_value = float(dp[remaining])
            mode = "dp_1d_numpy_accelerated"
            memory_note = "Nilai DP dikompresi ke O(W) dan diperbarui secara vektor dengan NumPy; keputusan rekonstruksi memakai O(NW) byte."
        except ImportError:
            dp = array.array("d", [0.0]) * (remaining + 1)
            for i, item in enumerate(optional):
                w, val = item["weight"], item["value"]
                if w > remaining:
                    continue
                decision_row = decisions[i]
                for cap in range(remaining, w - 1, -1):
                    candidate = dp[cap - w] + val
                    if candidate > dp[cap] + 1e-12:
                        dp[cap] = candidate
                        decision_row[cap] = 1
            best_optional_value = dp[remaining]
            mode = "dp_1d_terkompresi_python"
            memory_note = "Nilai DP dikompresi ke O(W); keputusan rekonstruksi memakai O(NW) byte. NumPy tidak terpasang sehingga pembaruan memakai loop Python."
        cap = remaining
        picked = []
        for i in range(n - 1, -1, -1):
            if decisions[i][cap]:
                item = optional[i]
                picked.append(item)
                cap -= item["weight"]
        selected.extend(picked)

    total_weight = sum(x["weight"] for x in selected)
    total_value = base_value + best_optional_value
    return {
        "result": total_value,
        "total_weight_kg_rounded_up": total_weight,
        "selected_item_ids": [x["id"] for x in selected],
        "selected_count": len(selected),
        "recursion_depth": 0,
        "states": cells,
        "status": "OK",
        "optimal": True,
        "mode": mode,
        "note": memory_note + " Berat fractional dibulatkan ke atas dalam satuan kg untuk menjaga kapasitas.",
    }


def knapsack_backtracking(
    items: list[dict[str, Any]], capacity: int, max_states: int = 300_000,
) -> dict[str, Any]:
    """Branch-and-bound iteratif dengan kendala pasangan mandatory/forbidden.

    mandatory_partner_id berarti memilih item mewajibkan item pasangannya.
    forbidden_partner_id diperlakukan sebagai konflik simetris: kedua item tidak
    boleh dipilih bersama. Stack eksplisit menjaga kedalaman rekursi Python = 0.
    """
    if capacity < 0:
        raise ValueError("Kapasitas W harus >= 0.")
    mandatory, optional, base_weight, base_value = split_knapsack_items(items, capacity)
    remaining = capacity - base_weight
    optional.sort(key=lambda x: (float("inf") if x["weight"] == 0 else x["value"] / x["weight"]), reverse=True)
    n = len(optional)
    weights = [x["weight"] for x in optional]
    values = [x["value"] for x in optional]
    id_to_index = {x["id"]: i for i, x in enumerate(optional)}
    bits = [1 << i for i in range(n)]

    # Bentuk relasi dependensi dan konflik berdasarkan ID barang dalam subset.
    requires = [0] * n
    conflicts = [0] * n
    missing_required: list[str] = []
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

    # Closure transitif: setiap dependency juga membawa dependency miliknya.
    closure = [0] * n
    closure_conflicts = [0] * n
    infeasible = [False] * n
    for root in range(n):
        mask = 0
        pending = [root]
        missing_in_closure = False
        while pending:
            j = pending.pop()
            if mask & bits[j]:
                continue
            mask |= bits[j]
            missing_in_closure = missing_in_closure or has_missing_dependency[j]
            dependency_mask = requires[j]
            while dependency_mask:
                low = dependency_mask & -dependency_mask
                dependency_index = low.bit_length() - 1
                pending.append(dependency_index)
                dependency_mask ^= low
        closure[root] = mask
        conflict_mask = 0
        scan = mask
        while scan:
            low = scan & -scan
            j = low.bit_length() - 1
            conflict_mask |= conflicts[j]
            scan ^= low
        closure_conflicts[root] = conflict_mask
        infeasible[root] = bool(mask & conflict_mask) or missing_in_closure

    prefix_w = [0]
    prefix_v = [0.0]
    for w, v in zip(weights, values):
        prefix_w.append(prefix_w[-1] + w)
        prefix_v.append(prefix_v[-1] + v)

    def upper_bound(i: int, current_weight: int, current_value: float) -> float:
        room = capacity - current_weight
        if room <= 0 or i >= n:
            return current_value
        target_weight = prefix_w[i] + room
        j = bisect.bisect_right(prefix_w, target_weight, lo=i + 1, hi=n + 1) - 1
        j = max(i, min(j, n))
        full_value = prefix_v[j] - prefix_v[i]
        used_optional_weight = prefix_w[j] - prefix_w[i]
        bound = current_value + full_value
        if j < n and used_optional_weight < room and weights[j] > 0:
            bound += (room - used_optional_weight) * (values[j] / weights[j])
        return bound

    best_value = base_value
    best_weight = base_weight
    best_mask = 0
    # State: (index, weight, value, selected_mask, blocked_mask, excluded_mask)
    stack: list[tuple[int, int, float, int, int, int]] = [(0, base_weight, base_value, 0, 0, 0)]
    states = 0
    complete = True
    while stack:
        if states >= max_states:
            complete = False
            break
        i, current_weight, current_value, selected_mask, blocked_mask, excluded_mask = stack.pop()
        states += 1
        if current_value > best_value + 1e-12:
            best_value, best_weight, best_mask = current_value, current_weight, selected_mask
        if i >= n:
            continue
        if upper_bound(i, current_weight, current_value) <= best_value + 1e-12:
            continue

        bit = bits[i]
        # Item yang sudah dipaksa oleh dependency atau diblokir konflik dilewati.
        if (selected_mask | blocked_mask | excluded_mask) & bit:
            stack.append((i + 1, current_weight, current_value, selected_mask, blocked_mask, excluded_mask))
            continue

        # Cabang tidak mengambil item i.
        stack.append((i + 1, current_weight, current_value, selected_mask, blocked_mask, excluded_mask | bit))

        # Cabang mengambil i beserta semua mandatory partner transitif.
        add_mask = closure[i]
        if not infeasible[i] and not (add_mask & (blocked_mask | excluded_mask)):
            new_selected = selected_mask | add_mask
            new_blocked = blocked_mask | closure_conflicts[i]
            if not (new_selected & new_blocked):
                delta_mask = add_mask & ~selected_mask
                add_weight = 0
                add_value = 0.0
                scan = delta_mask
                while scan:
                    low = scan & -scan
                    j = low.bit_length() - 1
                    add_weight += weights[j]
                    add_value += values[j]
                    scan ^= low
                new_weight = current_weight + add_weight
                if new_weight <= capacity:
                    stack.append((i + 1, new_weight, current_value + add_value,
                                  new_selected, new_blocked, excluded_mask))

    chosen = list(mandatory)
    for i, item in enumerate(optional):
        if (best_mask >> i) & 1:
            chosen.append(item)
    constraint_note = (
        " Kendala mandatory_partner_id dipenuhi secara transitif; forbidden_partner_id diperlakukan sebagai konflik simetris."
        if any(x.get("mandatory_partner_id") or x.get("forbidden_partner_id") for x in optional)
        else " Tidak ada relasi pasangan mandatory/forbidden pada subset ini."
    )
    if missing_required:
        constraint_note += " Referensi mandatory di luar subset: " + ", ".join(missing_required[:5])
    return {
        "result": best_value,
        "total_weight_kg_rounded_up": best_weight,
        "selected_item_ids": [x["id"] for x in chosen],
        "selected_count": len(chosen),
        "recursion_depth": 0,
        "states": states,
        "status": "OPTIMAL" if complete else "STATE_LIMIT_REACHED",
        "optimal": complete,
        "note": (
            ("Pencarian selesai; solusi optimal terbukti." if complete else
             f"Dihentikan setelah {states} state; solusi terbaik sementara, optimalitas belum terbukti.")
            + constraint_note
        ),
    }


def profile_call(fn: Callable[[], dict[str, Any]]) -> tuple[dict[str, Any], float, float, float]:
    """Ukur waktu, total peak traced memory, dan tambahan memory algoritma.

    Total peak mencakup dataset/graph yang masih hidup ketika algoritma berjalan,
    sehingga dapat dibandingkan secara lebih relevan dengan batas RAM perangkat.
    Nilai incremental disimpan sebagai informasi tambahan.
    """
    if not tracemalloc.is_tracing():
        tracemalloc.start()
    baseline_bytes, _ = tracemalloc.get_traced_memory()
    tracemalloc.reset_peak()
    start = time.perf_counter()
    result = fn()
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    _, peak_bytes = tracemalloc.get_traced_memory()
    total_peak_mb = peak_bytes / (1024 * 1024)
    incremental_peak_mb = max(0, peak_bytes - baseline_bytes) / (1024 * 1024)
    return result, elapsed_ms, total_peak_mb, incremental_peak_mb


def save_results(results: list[dict[str, Any]], output_dir: Path, metadata: dict[str, Any] | None = None) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "hasil_profiling.json"
    csv_path = output_dir / "hasil_profiling.csv"
    json_path.write_text(json.dumps({"metadata": metadata or {}, "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    columns = [
        "algoritma", "ukuran", "jumlah_data", "jumlah_edge", "kapasitas_W", "waktu_ms", "memori_peak_mb",
        "memori_incremental_mb", "kedalaman_rekursi", "nilai_hasil", "status", "optimal", "jumlah_state", "total_berat_kg", "jumlah_barang_dipilih", "catatan", "source", "target",
    ]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for r in results:
            writer.writerow({k: r.get(k, "") for k in columns})
    print(f"Hasil tersimpan: {json_path}")
    print(f"Hasil tabel CSV: {csv_path}")


def run_profile(args: argparse.Namespace) -> None:
    tracemalloc.start()
    node_rows, node_id_col = read_nodes(args.nodes)
    edge_rows, u_col, v_col, cost_col = read_edges(args.edges)
    item_rows, item_meta = read_items(args.items)
    dataset_counts = {"nodes": len(node_rows), "edges": len(edge_rows), "items": len(item_rows)}
    source = str(args.source)
    results: list[dict[str, Any]] = []

    # Bangun urutan BFS dari node 0 pada graf asli supaya subset rute kecil
    # tetap tersambung. Ini lebih bermakna daripada mengambil ID node 0..49
    # ketika 50 edge pertama kebetulan tidak menghubungkan source ke target.
    all_ids = [str(r[node_id_col]).strip() for r in node_rows]
    allowed_all = set(all_ids)
    adjacency: dict[str, list[tuple[str, float]]] = {x: [] for x in all_ids}
    edge_tuples: list[tuple[str, str, float]] = []
    for row in edge_rows:
        u = str(row.get(u_col, "")).strip()
        v = str(row.get(v_col, "")).strip()
        if u in allowed_all and v in allowed_all:
            cost = as_float(row.get(cost_col), cost_col)
            if cost < 0:
                raise ValueError("Dijkstra dan Floyd-Warshall mensyaratkan cost >= 0.")
            edge_tuples.append((u, v, cost))
            adjacency[u].append((v, cost))
            if args.undirected:
                adjacency[v].append((u, cost))
    if source not in adjacency:
        raise ValueError(f"Simpul asal {source} tidak ada pada dataset.")

    queue = deque([source])
    bfs_order = [source]
    seen = {source}
    tree_edges: list[tuple[str, str, float]] = []
    while queue:
        u = queue.popleft()
        for v, cost in adjacency[u]:
            if v not in seen:
                seen.add(v)
                bfs_order.append(v)
                tree_edges.append((u, v, cost))
                queue.append(v)
    if len(bfs_order) < min(50, len(all_ids)):
        raise ValueError("Graf dari source tidak memiliki cukup simpul terjangkau untuk sampel kecil.")

    demand_col = next((c for c in node_rows[0].keys() if norm_key(c) in {"demand", "population", "need"}), "")
    demand_by_id = {str(r[node_id_col]).strip(): as_float(r.get(demand_col, 0), demand_col or "demand") for r in node_rows}
    first50 = bfs_order[:min(50, len(bfs_order))]
    default_target = max((x for x in first50 if x != source), key=lambda x: demand_by_id.get(x, 0))
    requested_target = str(getattr(args, "target", "") or "").strip()
    target = requested_target if requested_target else default_target
    if target not in allowed_all:
        raise ValueError(f"Simpul tujuan {target} tidak ditemukan pada dataset nodes.")

    route_sizes = [("kecil", 50, 50), ("sedang", 250, None), ("besar", 1000, None), ("ekstrim", 5000, None)]
    tree_edge_set = {(u, v) for u, v, _ in tree_edges}
    for label, requested_n, edge_limit in route_sizes:
        n = min(requested_n, len(bfs_order))
        nodes = bfs_order[:n]
        node_set = set(nodes)
        if edge_limit is not None:
            # Sampel kecil: 49 edge pohon BFS yang menjamin keterhubungan,
            # ditambah edge valid pertama hingga maksimum 50 edge.
            selected_edges = [(u, v, c) for u, v, c in tree_edges if u in node_set and v in node_set]
            chosen_pairs = {(u, v) for u, v, _ in selected_edges}
            for u, v, c in edge_tuples:
                if u in node_set and v in node_set and (u, v) not in chosen_pairs:
                    selected_edges.append((u, v, c))
                    chosen_pairs.add((u, v))
                    if len(selected_edges) >= edge_limit:
                        break
            selected_edges = selected_edges[:edge_limit]
        else:
            selected_edges = [(u, v, c) for u, v, c in edge_tuples if u in node_set and v in node_set]
        graph: dict[str, list[tuple[str, float]]] = {node: [] for node in nodes}
        for u, v, c in selected_edges:
            graph[u].append((v, c))
            if args.undirected:
                graph[v].append((u, c))

        for name, function in (
            ("Divide and Conquer (Floyd-Warshall)", lambda ns=nodes, g=graph: divide_conquer_floyd(ns, g, source, target, args.dc_max_nodes)),
            ("Greedy (Dijkstra)", lambda g=graph: dijkstra_greedy(g, source, target)),
        ):
            try:
                result, elapsed, peak, incremental = profile_call(function)
                results.append({
                    "algoritma": name, "ukuran": label, "jumlah_data": len(nodes),
                    "jumlah_edge": len(selected_edges), "kapasitas_W": "",
                    "waktu_ms": round(elapsed, 3), "memori_peak_mb": round(peak, 3),
                    "memori_incremental_mb": round(incremental, 3),
                    "kedalaman_rekursi": result.get("recursion_depth", 0),
                    "nilai_hasil": result.get("result"), "status": result.get("status"),
                    "optimal": result.get("optimal"), "jumlah_state": result.get("states"),
                    "total_berat_kg": result.get("total_weight_kg_rounded_up", ""),
                    "jumlah_barang_dipilih": result.get("selected_count", ""),
                    "catatan": result.get("note", ""), "path": result.get("path", []),
                    "source": source, "target": target,
                })
            except Exception as exc:
                results.append({
                    "algoritma": name, "ukuran": label, "jumlah_data": len(nodes),
                    "jumlah_edge": len(selected_edges), "waktu_ms": "", "memori_peak_mb": "",
                    "kedalaman_rekursi": "", "nilai_hasil": "", "status": "ERROR", "optimal": "",
                    "jumlah_state": "", "total_berat_kg": "", "jumlah_barang_dipilih": "", "catatan": str(exc), "source": source, "target": target,
                })
        print(f"Rute {label}: {len(nodes)} node, {len(selected_edges)} edge, target={target}.")

    # Lepaskan CSV simpul/edge dan graf rute sebelum uji muatan agar peak memori
    # untuk DP tidak menumpuk dengan seluruh struktur graph yang sudah tidak dipakai.
    del node_rows, edge_rows, all_ids, allowed_all, adjacency, edge_tuples
    del queue, bfs_order, seen, tree_edges, first50, demand_by_id, node_set, selected_edges
    del nodes, graph, function
    gc.collect()

    item_sizes = [("kecil", 15, 150), ("sedang", 100, 1000), ("besar", 500, 5000), ("ekstrim", 2000, 20000)]
    for label, requested_n, capacity in item_sizes:
        n = min(requested_n, len(item_rows))
        sample = prepare_items(item_rows, item_meta, n)
        for name, function in (
            ("Dynamic Programming (Knapsack)", lambda it=sample, w=capacity: knapsack_dynamic_programming(it, w)),
            ("Backtracking (Branch-and-Bound)", lambda it=sample, w=capacity: knapsack_backtracking(it, w, args.bt_max_states)),
        ):
            try:
                result, elapsed, peak, incremental = profile_call(function)
                results.append({
                    "algoritma": name, "ukuran": label, "jumlah_data": len(sample),
                    "jumlah_edge": "", "kapasitas_W": capacity, "waktu_ms": round(elapsed, 3),
                    "memori_peak_mb": round(peak, 3), "memori_incremental_mb": round(incremental, 3),
                    "kedalaman_rekursi": result.get("recursion_depth", 0),
                    "nilai_hasil": result.get("result"), "status": result.get("status"),
                    "optimal": result.get("optimal"), "jumlah_state": result.get("states"),
                    "total_berat_kg": result.get("total_weight_kg_rounded_up", ""),
                    "jumlah_barang_dipilih": result.get("selected_count", ""),
                    "catatan": result.get("note", ""), "selected_item_ids": result.get("selected_item_ids", []),
                })
            except Exception as exc:
                results.append({
                    "algoritma": name, "ukuran": label, "jumlah_data": len(sample),
                    "jumlah_edge": "", "kapasitas_W": capacity, "waktu_ms": "", "memori_peak_mb": "",
                    "kedalaman_rekursi": "", "nilai_hasil": "", "status": "ERROR", "optimal": "",
                    "jumlah_state": "", "total_berat_kg": "", "jumlah_barang_dipilih": "", "catatan": str(exc),
                })
        print(f"Muatan {label}: {len(sample)} barang, W={capacity} kg diproses.")

    for row in results:
        row.setdefault("jumlah_data", "")
        row.setdefault("kapasitas_W", "")
    metadata = {
        "source": source,
        "target": target,
        "target_selection": "Simpul dengan demand tertinggi di antara 50 simpul pertama pada BFS dari source 0.",
        "graph_direction": "undirected" if args.undirected else "directed",
        "small_route_sample": "50 simpul dari BFS source dan maksimum 50 edge terhubung (pohon BFS + edge valid tambahan).",
        "dataset": dataset_counts,
    }
    save_results(results, Path(args.output), metadata)
    print("\nRingkasan (waktu ms | memori MB | hasil | status):")
    for r in results:
        print(f"- {r['algoritma']} [{r['ukuran']}]: {r.get('waktu_ms', '')} | {r.get('memori_peak_mb', '')} | {r.get('nilai_hasil', '')} | {r.get('status', '')}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Profil empat algoritma Proyek 2.")
    parser.add_argument("--nodes", required=True, help="CSV disaster_routing_nodes_L5_5000.csv")
    parser.add_argument("--edges", required=True, help="CSV disaster_routing_edges_L5_50000.csv")
    parser.add_argument("--items", required=True, help="CSV disaster_allocation_items_S5_2000.csv")
    parser.add_argument("--source", default="0", help="ID simpul asal; default 0")
    parser.add_argument("--target", default="", help="ID tujuan opsional; default demand tertinggi di antara 50 node pertama hasil BFS dari source")
    parser.add_argument("--undirected", action="store_true", help="Gunakan graf tidak berarah; default graf berarah sesuai kolom u -> v pada CSV")
    parser.add_argument("--dc-max-nodes", type=int, default=250, help="Batas aman D&C O(V^3); default 250")
    parser.add_argument("--bt-max-states", type=int, default=10_000, help="Batas state Backtracking per uji; default 10000 untuk membatasi waktu")
    parser.add_argument("--output", default="hasil_uji", help="Folder keluaran JSON dan CSV")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        run_profile(args)
    except (FileNotFoundError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
