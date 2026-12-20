# proyek2-algoritma-logistik
Implementasi algoritma Divide and Conquer, Greedy Dijkstra, Dynamic Programming, dan Backtracking untuk optimasi rute serta alokasi bantuan logistik.

Program ini mengimplementasikan empat pendekatan yang diminta pada lembar asesmen:

1. Divide and Conquer untuk rute: Floyd-Warshall dengan daftar simpul perantara yang dibagi secara rekursif.
2. Greedy untuk rute: Dijkstra menggunakan priority queue.
3. Dynamic Programming untuk muatan: 0/1 Knapsack. Ukuran kecil/sedang memakai tabel 2D; ukuran besar memakai kompresi 1D agar memori lebih hemat.
4. Backtracking untuk muatan: branch-and-bound dengan pemangkasan cabang. Penelusuran memakai stack eksplisit sehingga tidak menambah kedalaman rekursi Python.

Semua implementasi membaca CSV dan mengukur waktu dengan `time.perf_counter()` serta puncak alokasi memori Python dengan `tracemalloc`.

## 1. Berkas dataset yang dibutuhkan

Letakkan tiga CSV dari dosen bersama program (atau tulis path lengkapnya):

- `disaster_routing_nodes_L5_5000.csv`
- `disaster_routing_edges_L5_50000.csv`
- `disaster_allocation_items_S5_2000.csv`

Program mendeteksi beberapa variasi nama kolom. Kolom minimal yang diperlukan:

- Nodes: `node_id` (atau `id`).
- Edges: `u`, `v`, `cost` (atau alias umum `source/target/weight`).
- Items: `weight_kg` dan `urgency_value` (atau alias umum `weight/value`).

Program membutuhkan ID posko tujuan yang akan dituju. Nilai `node_id` asal secara default adalah `0`.

## 2. Menjalankan di Windows

Buka CMD/PowerShell pada folder proyek, lalu jalankan:

```bat
py -3 proyek2_algoritma.py --nodes "disaster_routing_nodes_L5_5000.csv" --edges "disaster_routing_edges_L5_50000.csv" --items "disaster_allocation_items_S5_2000.csv" --target "ID_POSKO_TUJUAN" --output "hasil_uji"
```

Ganti `ID_POSKO_TUJUAN` dengan ID posko sebenarnya dari file nodes. Bila jalur pada CSV merupakan graf berarah, tambahkan `--directed`.

Contoh jika ID posko tujuan adalah `431`:

```bat
py -3 proyek2_algoritma.py --nodes "disaster_routing_nodes_L5_5000.csv" --edges "disaster_routing_edges_L5_50000.csv" --items "disaster_allocation_items_S5_2000.csv" --target "431" --output "hasil_uji"
```

## 3. Keluaran

Folder `hasil_uji` berisi:

- `hasil_profiling.csv`: tabel hasil pengukuran yang mudah dibuka di Excel.
- `hasil_profiling.json`: hasil lengkap, termasuk jalur rute dan ID barang terpilih.

Untuk setiap percobaan, catat waktu dalam ms, memori peak dalam MB, kedalaman rekursi, nilai hasil, status, dan catatan. `tracemalloc` mengukur alokasi memori Python yang terlacak; bukan seluruh memori fisik sistem operasi.

## 4. Ukuran pengujian dan pengaman

Script mencoba empat skala sesuai rentang dalam lembar tugas:

| Jenis | Ukuran | Kapasitas |
|---|---:|---:|
| Rute kecil | 50 node dan maksimum 50 edge terhubung pertama | - |
| Rute sedang | 250 node | - |
| Rute besar | 1.000 node | - |
| Rute ekstrim | 5.000 node | - |
| Muatan kecil | 15 barang | 150 kg |
| Muatan sedang | 100 barang | 1.000 kg |
| Muatan besar | 500 barang | 5.000 kg |
| Muatan ekstrim | 2.000 barang | 20.000 kg |

**Pengaman D&C:** default `--dc-max-nodes 250`. D&C berbasis Floyd-Warshall memiliki waktu O(V^3) dan memori O(V^2), sehingga pengujian 1.000/5.000 simpul otomatis dilewati agar tidak menghabiskan waktu/memori. Untuk mengubah batas, gunakan `--dc-max-nodes`, tetapi lakukan hanya bila perangkat memadai.

**Pengaman Backtracking:** default `--bt-max-states 300000` state per pengujian. Backtracking memiliki kompleksitas eksponensial pada kasus terburuk. Jika batas tercapai, status menjadi `STATE_LIMIT_REACHED` dan nilai yang dilaporkan adalah solusi terbaik sementara, bukan klaim optimum terbukti. Untuk dataset 15 barang, pencarian biasanya dapat diselesaikan penuh.

## 5. Asumsi yang perlu diperiksa

- Cost edge harus nonnegatif agar Dijkstra valid.
- Secara default graph dianggap tidak berarah. Tambahkan `--directed` bila CSV berarah.
- Bobot barang disimpan dalam satuan kilogram integer untuk DP. Bobot pecahan dibulatkan ke atas agar solusi tidak melampaui kapasitas truk; pembulatan ini konservatif.
- Jika CSV memuat kolom `mandatory`/`wajib` atau `forbidden`/`dilarang`, aturan tersebut diterapkan sebagai kendala tambahan. Bila tidak ada, semua barang dianggap opsional.

## 6. Interpretasi hasil

Jangan mengisi tabel asesmen dengan angka perkiraan. Salin angka dari `hasil_profiling.csv` setelah program berhasil dijalankan menggunakan dataset asli. Periksa kolom `status` dan `optimal`: solusi Backtracking yang mencapai batas state tidak boleh ditulis sebagai solusi optimal.
