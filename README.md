# Proyek 2 - Algoritma Perutean dan Alokasi Bantuan

Program ini mengimplementasikan empat pendekatan pada lembar asesmen:

1. **Divide and Conquer (rute):** Floyd-Warshall dengan rentang simpul perantara yang dibagi secara rekursif. Cara ini tetap exact, tetapi kompleksitasnya `O(V^3)` waktu dan `O(V^2)` memori.
2. **Greedy (rute):** Dijkstra dengan priority queue, optimal untuk edge dengan `cost` nonnegatif. Kompleksitasnya `O((V+E) log V)`.
3. **Dynamic Programming (muatan):** 0/1 Knapsack. Data kecil/sedang memakai tabel 2D; data besar memakai DP 1D dan tabel keputusan byte untuk rekonstruksi.
4. **Backtracking (muatan):** branch-and-bound dengan batas atas fraksional dan stack eksplisit. Relasi `mandatory_partner_id` diperlakukan sebagai kewajiban memilih pasangan; `forbidden_partner_id` diperlakukan sebagai konflik simetris.

## Dataset

Letakkan tiga file CSV dosen di folder yang sama dengan program:

- `disaster_routing_nodes_L5_5000.csv`
- `disaster_routing_edges_L5_50000.csv`
- `disaster_allocation_items_S5_2000.csv`

Header dataset yang diperiksa:

- Nodes: `node_id, zone_id, x, y, demand`
- Edges: `u, v, travel_time_min, risk_score, cost`
- Items: `item_id, category, weight_kg, urgency_value, service_time_min, mandatory_partner_id, forbidden_partner_id`

Secara default graph diperlakukan **berarah** (`u -> v`), karena setiap baris CSV menyimpan arah edge dan hampir tidak ada pasangan edge balik yang identik. Tambahkan `--undirected` hanya bila dosen mengonfirmasi jalur dua arah.

## Menjalankan di Windows

Buka CMD/PowerShell pada folder proyek:

```bat
py -3 proyek2_algoritma.py --nodes "disaster_routing_nodes_L5_5000.csv" --edges "disaster_routing_edges_L5_50000.csv" --items "disaster_allocation_items_S5_2000.csv" --output "hasil_uji"
```

Simpul asal default adalah `0`. Tujuan default dipilih sebagai simpul dengan `demand` tertinggi di antara 50 simpul pertama yang ditemukan melalui BFS dari simpul 0. Untuk menentukan tujuan sendiri, misalnya `1286`, gunakan `--target "1286"`.

## Ukuran pengujian

| Jenis | Ukuran | Kapasitas |
|---|---:|---:|
| Rute kecil | 50 simpul, maksimum 50 edge yang tersambung dari BFS | - |
| Rute sedang | 250 simpul, seluruh edge induced pada subset tersebut | - |
| Rute besar | 1.000 simpul | - |
| Rute ekstrem | 5.000 simpul / seluruh dataset | - |
| Muatan kecil | 15 barang | 150 kg |
| Muatan sedang | 100 barang | 1.000 kg |
| Muatan besar | 500 barang | 5.000 kg |
| Muatan ekstrem | 2.000 barang | 20.000 kg |

Sampel rute kecil diambil dari urutan BFS supaya jalur dari node 0 benar-benar tersambung; mengambil 50 ID node pertama dan 50 baris edge pertama secara mentah dapat menghasilkan graf kecil yang tidak terhubung. Sampel tujuan dicatat pada metadata hasil.

## Pengaman komputasi

- **D&C/Floyd-Warshall:** default `--dc-max-nodes 250`. Ukuran 1.000 dan 5.000 dilewati dengan status `SKIPPED_LIMIT`, karena `O(V^3)` akan membutuhkan komputasi sangat besar. Ini adalah batas pengaman, bukan hasil pengukuran waktu algoritma pada ukuran tersebut.
- **Backtracking:** default `--bt-max-states 10000` state per percobaan. Jika batas tercapai, status `STATE_LIMIT_REACHED`; hasil terbaik sementara bukan bukti optimum.
- **DP:** ukuran 2.000 barang dan `W=20.000` memerlukan sekitar 40 juta pembaruan sel. Implementasi menggunakan DP 1D dengan penyimpanan keputusan per sel agar kebutuhan memori nilai DP lebih rendah.

## Kendala mandatory/forbidden

Dalam CSV ini, `mandatory_partner_id` dan `forbidden_partner_id` berisi ID barang pasangan, bukan nilai boolean. Untuk Backtracking:

- Jika barang dipilih, `mandatory_partner_id` harus ikut dipilih (termasuk dependency berantai).
- `forbidden_partner_id` diperlakukan sebagai konflik simetris: dua barang tidak boleh dipilih bersama.
- Jika pasangan wajib berada di luar subset uji, barang yang mewajibkannya tidak dapat dipilih pada subset tersebut.

Dynamic Programming mengoptimalkan batas berat dan nilai urgensi saja sesuai fokus 0/1 Knapsack pada instruksi. Dengan demikian, hasil DP dan Backtracking pada CSV ini dapat berbeda karena Backtracking juga mematuhi kendala pasangan. Perbedaan ini perlu disebutkan saat membandingkan hasil.

## Pengukuran

Program mengukur waktu menggunakan `time.perf_counter()` dan peak memori terlacak menggunakan `tracemalloc`. Kolom `memori_peak_mb` mencatat total peak Python yang terlacak saat algoritma dijalankan (termasuk dataset/graph yang masih berada di memori); `memori_incremental_mb` mencatat tambahan peak dari fungsi algoritma di atas baseline tersebut. Setelah pengujian rute selesai, data simpul/edge dan graph dilepas sebelum pengujian muatan agar penggunaan memori tidak menumpuk. `tracemalloc` mengukur alokasi Python yang terlacak, bukan seluruh RAM OS atau memori native setiap pustaka.

Hasil disimpan pada folder `hasil_uji`:

- `hasil_profiling.csv`: tabel pengujian yang dapat dibuka di Excel.
- `hasil_profiling.json`: hasil lengkap, path rute, ID barang terpilih, dan metadata target.

Untuk DP pada ukuran besar, instal NumPy agar vektorisasi dapat dipakai:

```bat
py -3 -m pip install numpy
```

## Interpretasi lintas perangkat

Batas yang tertulis pada lembar asesmen adalah 10.000 ms untuk komputer kantor dan 500 ms, 64 MB, serta kedalaman rekursi maksimum 1.000 untuk perangkat lapangan. Pengukuran yang dihasilkan adalah pengukuran pada komputer tempat program dijalankan. Angka tersebut tidak otomatis mewakili HP/tablet; kelayakan HP harus dikonfirmasi dengan menjalankan program pada perangkat sasaran atau perangkat dengan spesifikasi setara.


## Ringkasan benchmark pada dataset dosen

Dataset asli yang disertakan diuji pada Linux x86_64, Python 3.13.5, Intel Xeon Platinum 8573C (3 CPU tersedia untuk proses). Angka di bawah adalah satu kali pengukuran pada runner ini, bukan hasil pengukuran laptop/HP mahasiswa.

| Algoritma | Ukuran uji | Waktu | Peak memori Python terlacak | Hasil |
|---|---:|---:|---:|---|
| Dijkstra | 5.000 simpul / 50.000 edge | 2,010 ms | 39,087 MB | cost 134; rute 0 -> 1277 -> 1286 |
| Divide and Conquer / Floyd-Warshall | 250 simpul | 116,756 ms | 31,989 MB | cost 134; ukuran 1.000/5.000 dilewati oleh pengaman |
| Dynamic Programming | 2.000 barang / W=20.000 kg | 209,358 ms | 41,347 MB | urgency 367.476; optimum DP terbukti |
| Backtracking | 2.000 barang / W=20.000 kg | 585,240 ms | 4,337 MB | urgency 365.602 sementara; batas 10.000 state tercapai, optimum belum terbukti |

Catatan interpretasi:

- Tujuan rute uji dipilih otomatis sebagai node dengan `demand` tertinggi di antara 50 node pertama yang dijangkau BFS dari node 0 (node 1286, demand 119), sebab lembar tugas tidak menyebutkan ID tujuan tertentu.
- Semua edge diperlakukan berarah sesuai kolom `u` ke `v`; seluruh `cost` pada dataset tidak negatif.
- Dynamic Programming memaksimalkan nilai dengan batas berat 0/1 Knapsack. Backtracking juga mematuhi `mandatory_partner_id` dan `forbidden_partner_id`, sehingga kumpulan kendalanya berbeda dan nilai hasil keduanya tidak boleh disebut perbandingan dua optimum dengan syarat identik.
- Hasil Backtracking untuk 100, 500, dan 2.000 barang adalah solusi terbaik sementara setelah 10.000 state, bukan solusi optimum yang telah terbukti.
- “Memori” adalah peak alokasi Python yang dilacak `tracemalloc`, bukan seluruh penggunaan RAM sistem. Kelayakan HP/tablet masih harus diuji langsung pada perangkat sasaran.
