"""Menyimpan hasil satu algoritma dalam format JSON dan CSV."""

import csv
import json
from datetime import datetime
from pathlib import Path


def save_result(result: dict, algorithm_key: str, size_key: str, output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = f"hasil_{algorithm_key}_{size_key}_{timestamp}"
    json_path = output_dir / f"{base_name}.json"
    csv_path = output_dir / f"{base_name}.csv"

    json_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    columns = [
        "algoritma", "ukuran", "jumlah_data", "jumlah_edge", "kapasitas_W",
        "waktu_ms", "memori_peak_mb", "nilai_hasil", "status", "optimal",
        "jumlah_state", "kedalaman_rekursi", "source", "target", "path",
        "total_berat_kg", "jumlah_barang_dipilih", "selected_item_ids", "catatan",
    ]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        row = dict(result)
        for key in ("path", "selected_item_ids"):
            if key in row:
                row[key] = json.dumps(row[key], ensure_ascii=False)
        writer.writerow({key: row.get(key, "") for key in columns})

    return json_path, csv_path
