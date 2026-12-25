# Proyek 2 DAA - Versi Revisi

Program ini dibuat agar **satu algoritma dijalankan dalam satu waktu**. Buka `main.py` di Visual Studio Code, lalu tekan tombol **Run Python File**.

## Algoritma yang tersedia

1. **Greedy - Dijkstra**: mencari jalur dengan total bobot minimum pada graf berbobot nonnegatif.
2. **Divide and Conquer - Floyd-Warshall**: menghitung jalur terpendek semua pasangan simpul; pivot diproses dengan pembagian rentang rekursif. Kompleksitas tetap O(V^3), sehingga dibatasi maksimal 250 node.
3. **Dynamic Programming - Knapsack**: memilih barang dengan nilai urgensi maksimum sesuai kapasitas. Penyimpanan nilai DP memakai satu baris agar lebih hemat memori.
4. **Backtracking - Branch and Bound**: mencoba cabang pilihan barang dengan pemangkasan batas atas; mendukung relasi `mandatory_partner_id` dan `forbidden_partner_id`.

## Struktur folder

```text
Proyek2_DAA_Revisi/
├── main.py
├── runner.py
├── algorithms/
│   ├── dijkstra.py
│   ├── floyd_warshall.py
│   ├── knapsack_dp.py
│   ├── knapsack_common.py
│   └── backtracking.py
├── helpers/
│   ├── data_loader.py
│   ├── profiler.py
│   └── result_writer.py
├── data/
└── hasil_uji/
```

## Dataset yang diperlukan

Unduh dataset CSV asli yang sama seperti versi proyek sebelumnya, kemudian letakkan di folder `data` dengan nama tepat berikut:

- `disaster_routing_nodes_L5_5000.csv`
- `disaster_routing_edges_L5_50000.csv`
- `disaster_allocation_items_S5_2000.csv`

Folder `data` pada ZIP hanya berisi petunjuk; file dataset asli tidak disertakan.

## Cara menjalankan

1. Ekstrak ZIP.
2. Buka Visual Studio Code.
3. Pilih **File > Open Folder**, lalu pilih folder `Proyek2_DAA_Revisi`.
4. Pastikan tiga dataset CSV telah diletakkan di folder `data`.
5. Buka `main.py`.
6. Tekan tombol **Run Python File** di kanan atas.
7. Pilih angka algoritma dari menu.
8. Pilih ukuran data. Untuk percobaan awal, gunakan ukuran **kecil**.

Tidak perlu memasang library tambahan. Program menggunakan library bawaan Python.

## Ukuran pengujian

| Pilihan | Routing (node) | Knapsack (barang) | Kapasitas |
|---|---:|---:|---:|
| Kecil | 50 | 15 | 150 kg |
| Sedang | 250 | 100 | 1.000 kg |
| Besar | 1.000 | 500 | 5.000 kg |
| Ekstrim | 5.000 | 2.000 | 20.000 kg |

Floyd-Warshall hanya menerima ukuran kecil dan sedang (maksimal 250 node), karena kompleksitas waktunya O(V^3). Backtracking memakai batas 10.000 state agar waktu proses tidak terkendali. Ukuran ekstrem pada Dynamic Programming dapat memerlukan waktu lebih lama, jadi mulai dari ukuran kecil atau sedang.

## Hasil pengujian

Setiap proses menyimpan hasil terpisah ke folder `hasil_uji` dalam dua format:

- JSON: menyimpan hasil dan detail tambahan.
- CSV: mudah dibuka dengan Excel.

Nama file memuat algoritma, ukuran data, dan waktu pengujian sehingga hasil sebelumnya tidak tertimpa.

## Catatan penting

- Pilihan menu hanya menjalankan **satu algoritma** dan **satu ukuran data** pada setiap proses.
- Dataset hanya dibaca saat algoritma yang memerlukannya dipilih.
- Graf secara default berarah sesuai kolom `u -> v`; saat program bertanya, masukkan `y` untuk menjadikannya tidak berarah.
- Bobot edge harus nonnegatif untuk Dijkstra dan Floyd-Warshall.
- Dynamic Programming memproses flag barang wajib/dilarang. Relasi antarbarang melalui `mandatory_partner_id` dan `forbidden_partner_id` diproses oleh Backtracking.
