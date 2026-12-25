"""Menu dan pengatur eksekusi: hanya satu algoritma dijalankan setiap pilihan."""

import csv
from pathlib import Path

from algorithms.backtracking import knapsack_backtracking
from algorithms.dijkstra import dijkstra
from algorithms.floyd_warshall import floyd_warshall_divide_conquer
from algorithms.knapsack_dp import knapsack_dynamic_programming
from helpers.data_loader import load_items, load_routing_sample
from helpers.profiler import profile
from helpers.result_writer import save_result


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUTPUT = ROOT / "hasil_uji"

ROUTING_SIZES = {
    "1": ("kecil", 50, 50),
    "2": ("sedang", 250, None),
    "3": ("besar", 1000, None),
    "4": ("ekstrim", 5000, None),
}
ITEM_SIZES = {
    "1": ("kecil", 15, 150),
    "2": ("sedang", 100, 1000),
    "3": ("besar", 500, 5000),
    "4": ("ekstrim", 2000, 20000),
}

DATASETS = {
    "nodes": DATA / "disaster_routing_nodes_L5_5000.csv",
    "edges": DATA / "disaster_routing_edges_L5_50000.csv",
    "items": DATA / "disaster_allocation_items_S5_2000.csv",
}


def show_menu() -> str:
    print("\n" + "=" * 54)
    print("             PROYEK 2 - ANALISIS ALGORITMA")
    print("=" * 54)
    print("Pilih SATU algoritma yang ingin dijalankan:")
    print("1. Greedy - Dijkstra")
    print("2. Divide and Conquer - Floyd-Warshall")
    print("3. Dynamic Programming - Knapsack")
    print("4. Backtracking - Branch and Bound")
    print("0. Keluar")
    return input("Pilihan algoritma: ").strip()


def choose_size(size_options: dict) -> tuple[str, int, int | None]:
    print("\nPilih ukuran data:")
    for key, (label, count, extra) in size_options.items():
        extra_text = f", kapasitas {extra} kg" if extra is not None and size_options is ITEM_SIZES else ""
        print(f"{key}. {label.title()} - {count} data{extra_text}")
    while True:
        choice = input("Ukuran data (1-4): ").strip()
        if choice in size_options:
            return size_options[choice]
        print("Pilihan tidak valid. Masukkan angka 1 sampai 4.")


def run_routing(algorithm_key: str, size: tuple, source: str, target: str, undirected: bool) -> None:
    size_name, node_limit, edge_limit = size
    if algorithm_key == "floyd_warshall" and node_limit > 250:
        print("\nFloyd-Warshall dibatasi maksimal 250 node karena kompleksitas waktunya O(V^3).")
        print("Pilih ukuran kecil atau sedang agar komputer tidak terbebani.")
        return

    nodes, graph, chosen_target, source, edge_count = load_routing_sample(
        DATASETS["nodes"], DATASETS["edges"], node_limit, edge_limit,
        source, target, undirected,
    )

    if algorithm_key == "dijkstra":
        algorithm_name = "Greedy - Dijkstra"
        function = lambda: dijkstra(graph, source, chosen_target)
    else:
        algorithm_name = "Divide and Conquer - Floyd-Warshall"
        function = lambda: floyd_warshall_divide_conquer(
            nodes, graph, source, chosen_target, max_nodes=250
        )

    result, elapsed, memory = profile(function)
    output = {
        "algoritma": algorithm_name,
        "ukuran": size_name,
        "jumlah_data": len(nodes),
        "jumlah_edge": edge_count,
        "waktu_ms": elapsed,
        "memori_peak_mb": memory,
        "source": source,
        "target": chosen_target,
        "nilai_hasil": result.get("result"),
        "status": result.get("status"),
        "optimal": result.get("optimal"),
        "jumlah_state": result.get("states"),
        "kedalaman_rekursi": result.get("recursion_depth"),
        "path": result.get("path", []),
        "catatan": result.get("note", ""),
    }
    show_result(output)
    json_path, csv_path = save_result(output, algorithm_key, size_name, OUTPUT)
    print(f"\nHasil disimpan ke:\n- {json_path}\n- {csv_path}")


def run_allocation(algorithm_key: str, size: tuple) -> None:
    size_name, item_limit, capacity = size
    items = load_items(DATASETS["items"], item_limit)

    if algorithm_key == "knapsack_dp":
        algorithm_name = "Dynamic Programming - Knapsack"
        function = lambda: knapsack_dynamic_programming(items, capacity)
    else:
        algorithm_name = "Backtracking - Branch and Bound"
        function = lambda: knapsack_backtracking(items, capacity, max_states=10_000)

    if item_limit == 2000:
        print("\nCatatan: ukuran ekstrem menggunakan 2.000 barang. Proses dapat lebih lama.")

    result, elapsed, memory = profile(function)
    output = {
        "algoritma": algorithm_name,
        "ukuran": size_name,
        "jumlah_data": len(items),
        "kapasitas_W": capacity,
        "waktu_ms": elapsed,
        "memori_peak_mb": memory,
        "nilai_hasil": result.get("result"),
        "status": result.get("status"),
        "optimal": result.get("optimal"),
        "jumlah_state": result.get("states"),
        "kedalaman_rekursi": result.get("recursion_depth"),
        "total_berat_kg": result.get("total_weight_kg_rounded_up"),
        "jumlah_barang_dipilih": result.get("selected_count"),
        "selected_item_ids": result.get("selected_item_ids", []),
        "catatan": result.get("note", ""),
    }
    show_result(output)
    json_path, csv_path = save_result(output, algorithm_key, size_name, OUTPUT)
    print(f"\nHasil disimpan ke:\n- {json_path}\n- {csv_path}")


def show_result(result: dict) -> None:
    print("\n" + "-" * 54)
    print("HASIL PENGUJIAN")
    print("-" * 54)
    print(f"Algoritma      : {result['algoritma']}")
    print(f"Ukuran data    : {result['ukuran']} ({result['jumlah_data']} data)")
    print(f"Waktu          : {result['waktu_ms']} ms")
    print(f"Memori puncak  : {result['memori_peak_mb']} MB")
    print(f"Nilai hasil    : {result.get('nilai_hasil')}")
    print(f"Status         : {result.get('status')}")
    print(f"Optimal        : {result.get('optimal')}")
    if "source" in result:
        print(f"Rute           : {result['source']} -> {result['target']}")
        print(f"Jalur          : {' -> '.join(result.get('path', [])) or '(tidak ditemukan)'}")
    if "kapasitas_W" in result:
        print(f"Kapasitas      : {result['kapasitas_W']} kg")
        print(f"Total berat    : {result.get('total_berat_kg')} kg")
        print(f"Jumlah barang  : {result.get('jumlah_barang_dipilih')}")
        ids = result.get("selected_item_ids", [])
        print(f"ID barang      : {', '.join(ids[:20]) or '(tidak ada)'}")
        if len(ids) > 20:
            print(f"                 ... dan {len(ids) - 20} barang lainnya")
    print(f"Jumlah state   : {result.get('jumlah_state')}")
    print(f"Catatan        : {result.get('catatan')}")


def main() -> None:
    while True:
        choice = show_menu()
        if choice == "0":
            print("Program selesai. Terima kasih!")
            break
        if choice not in {"1", "2", "3", "4"}:
            print("Pilihan tidak tersedia. Coba lagi.")
            continue

        try:
            if choice in {"1", "2"}:
                size = choose_size(ROUTING_SIZES)
                source = input("Node asal [default 0]: ").strip() or "0"
                target = input("Node tujuan [kosong = otomatis]: ").strip()
                direction = input("Graf tidak berarah? (y/N): ").strip().lower()
                undirected = direction == "y"
                run_routing(
                    "dijkstra" if choice == "1" else "floyd_warshall",
                    size, source, target, undirected,
                )
            else:
                size = choose_size(ITEM_SIZES)
                run_allocation(
                    "knapsack_dp" if choice == "3" else "backtracking", size
                )
        except (FileNotFoundError, ValueError, csv.Error) as error:
            print(f"\nTidak dapat menjalankan algoritma: {error}")
        except KeyboardInterrupt:
            print("\nProses dihentikan oleh pengguna.")

        input("\nTekan Enter untuk kembali ke menu...")
