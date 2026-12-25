"""Membaca dataset CSV dan menyiapkan sampel yang diperlukan algoritma."""

import csv
import math
import re
from pathlib import Path


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text).strip().lower())


def read_csv(path: Path) -> tuple[list[dict], list[str]]:
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {path}\nLetakkan file CSV asli ke folder data sesuai README.md."
        )

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        sample = file.read(4096)
        file.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(file, dialect=dialect)
        if not reader.fieldnames:
            raise ValueError(f"Header CSV tidak ditemukan: {path.name}")
        return [dict(row) for row in reader], list(reader.fieldnames)


def find_column(columns: list[str], aliases: tuple[str, ...], description: str) -> str:
    normalized = {normalize(column): column for column in columns}
    for alias in aliases:
        if normalize(alias) in normalized:
            return normalized[normalize(alias)]
    raise ValueError(
        f"Kolom {description} tidak ditemukan. Header yang tersedia: {columns}"
    )


def to_float(value, field: str) -> float:
    try:
        number = float(str(value).strip().replace(",", "."))
    except (TypeError, ValueError) as error:
        raise ValueError(f"Nilai {field} tidak valid: {value!r}") from error
    if not math.isfinite(number):
        raise ValueError(f"Nilai {field} harus berupa angka yang valid.")
    return number


def to_bool(value) -> bool:
    return normalize(str(value)) in {
        "1", "true", "yes", "y", "ya", "wajib", "mandatory", "forbidden", "dilarang"
    }


def load_routing_sample(
    nodes_path: Path,
    edges_path: Path,
    node_limit: int,
    edge_limit: int | None,
    source: str,
    target: str = "",
    undirected: bool = False,
) -> tuple[list[str], dict[str, list[tuple[str, float]]], str, str, int]:
    node_rows, node_columns = read_csv(nodes_path)
    edge_rows, edge_columns = read_csv(edges_path)

    id_column = find_column(node_columns, ("node_id", "id", "nodeid", "kode_node"), "ID simpul")
    u_column = find_column(edge_columns, ("u", "source", "src", "from", "node_u", "start_id"), "simpul asal edge")
    v_column = find_column(edge_columns, ("v", "target", "dst", "to", "node_v", "end_id"), "simpul tujuan edge")
    cost_column = find_column(edge_columns, ("cost", "weight", "distance", "edge_cost", "biaya"), "bobot edge")

    all_ids = [str(row[id_column]).strip() for row in node_rows if row.get(id_column) not in (None, "")]
    allowed = set(all_ids)
    adjacency = {node: [] for node in all_ids}
    edges = []

    for row in edge_rows:
        u = str(row.get(u_column, "")).strip()
        v = str(row.get(v_column, "")).strip()
        if u not in allowed or v not in allowed:
            continue
        cost = to_float(row.get(cost_column), cost_column)
        if cost < 0:
            raise ValueError("Bobot edge tidak boleh negatif untuk Dijkstra/Floyd-Warshall.")
        edges.append((u, v, cost))
        adjacency[u].append((v, cost))
        if undirected:
            adjacency[v].append((u, cost))

    if source not in adjacency:
        raise ValueError(f"Node asal {source!r} tidak ditemukan dalam dataset.")

    # BFS memilih subset node yang terjangkau agar sampel rute tidak acak.
    queue = [source]
    bfs_order = [source]
    tree_edges = []
    seen = {source}
    head = 0
    while head < len(queue):
        node = queue[head]
        head += 1
        for neighbour, cost in adjacency[node]:
            if neighbour not in seen:
                seen.add(neighbour)
                queue.append(neighbour)
                bfs_order.append(neighbour)
                tree_edges.append((node, neighbour, cost))

    sample_nodes = bfs_order[:min(node_limit, len(bfs_order))]
    if not sample_nodes:
        raise ValueError("Tidak ada node yang dapat diproses dari node asal.")
    node_set = set(sample_nodes)

    if target:
        if target not in node_set:
            raise ValueError(
                f"Target {target!r} tidak termasuk {len(sample_nodes)} node pada ukuran sampel ini. "
                "Pilih ukuran yang lebih besar atau kosongkan target agar dipilih otomatis."
            )
        selected_target = target
    else:
        demand_column = next(
            (column for column in node_columns if normalize(column) in {"demand", "population", "need"}),
            None,
        )
        demand = {}
        for row in node_rows:
            node_id = str(row.get(id_column, "")).strip()
            raw = row.get(demand_column, 0) if demand_column else 0
            demand[node_id] = to_float(raw or 0, demand_column or "demand")
        candidates = [node for node in sample_nodes[:50] if node != source]
        selected_target = max(candidates, key=lambda node: demand.get(node, 0)) if candidates else source

    if edge_limit is None:
        selected_edges = [edge for edge in edges if edge[0] in node_set and edge[1] in node_set]
    else:
        # Untuk sampel kecil, masukkan edge BFS lebih dulu agar jalur tetap terhubung.
        selected_edges = [edge for edge in tree_edges if edge[0] in node_set and edge[1] in node_set]
        used_pairs = {(u, v) for u, v, _ in selected_edges}
        for u, v, cost in edges:
            if u in node_set and v in node_set and (u, v) not in used_pairs:
                selected_edges.append((u, v, cost))
                used_pairs.add((u, v))
            if len(selected_edges) >= edge_limit:
                break
        selected_edges = selected_edges[:edge_limit]

    graph = {node: [] for node in sample_nodes}
    for u, v, cost in selected_edges:
        graph[u].append((v, cost))
        if undirected:
            graph[v].append((u, cost))

    return sample_nodes, graph, selected_target, source, len(selected_edges)


def load_items(items_path: Path, limit: int) -> list[dict]:
    rows, columns = read_csv(items_path)
    weight_column = find_column(columns, ("weight_kg", "weight", "berat_kg", "berat"), "berat barang")
    value_column = find_column(columns, ("urgency_value", "urgency_val", "urgency", "value", "nilai_urgensi"), "nilai urgensi")
    id_column = next(
        (column for column in columns if normalize(column) in {"itemid", "id", "kodebarang", "itemcode"}),
        None,
    )
    mandatory_column = next(
        (column for column in columns if normalize(column) in {"mandatory", "ismandatory", "mustinclude", "wajib"}),
        None,
    )
    forbidden_column = next(
        (column for column in columns if normalize(column) in {"forbidden", "isforbidden", "prohibited", "dilarang"}),
        None,
    )
    required_column = next(
        (column for column in columns if normalize(column) in {"mandatorypartnerid", "mandatorypartner", "requiredpartnerid"}),
        None,
    )
    conflict_column = next(
        (column for column in columns if normalize(column) in {"forbiddenpartnerid", "forbiddenpartner", "conflictingpartnerid"}),
        None,
    )

    items = []
    for index, row in enumerate(rows[:limit], start=1):
        raw_weight = to_float(row.get(weight_column), weight_column)
        value = to_float(row.get(value_column), value_column)
        if raw_weight < 0:
            raise ValueError(f"Berat barang pada baris {index} tidak boleh negatif.")

        item_id = str(row.get(id_column, "") if id_column else index).strip() or str(index)
        mandatory = to_bool(row.get(mandatory_column, "")) if mandatory_column else False
        forbidden = to_bool(row.get(forbidden_column, "")) if forbidden_column else False
        if mandatory and forbidden:
            raise ValueError(f"Barang {item_id} sekaligus ditandai wajib dan dilarang.")

        required_id = str(row.get(required_column, "") or "").strip() if required_column else ""
        conflict_id = str(row.get(conflict_column, "") or "").strip() if conflict_column else ""
        if required_id in {"0", "0.0", "None"}:
            required_id = ""
        if conflict_id in {"0", "0.0", "None"}:
            conflict_id = ""

        items.append({
            "id": item_id,
            "weight": math.ceil(raw_weight - 1e-12),
            "value": value,
            "mandatory": mandatory,
            "forbidden": forbidden,
            "mandatory_partner_id": required_id,
            "forbidden_partner_id": conflict_id,
        })

    if not items:
        raise ValueError("Dataset barang kosong.")
    return items
