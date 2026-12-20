@echo off
setlocal
cd /d "%~dp0"
echo Memeriksa dependensi NumPy untuk DP ukuran besar...
py -3 -m pip install -r requirements.txt
if errorlevel 1 echo Peringatan: NumPy gagal dipasang. Program tetap memiliki fallback Python, tetapi DP besar mungkin lebih lambat.
echo.
set /p TARGET=Masukkan node_id tujuan (kosong = otomatis): 
if "%TARGET%"=="" (
  py -3 proyek2_algoritma.py --nodes "disaster_routing_nodes_L5_5000.csv" --edges "disaster_routing_edges_L5_50000.csv" --items "disaster_allocation_items_S5_2000.csv" --output "hasil_uji"
) else (
  py -3 proyek2_algoritma.py --nodes "disaster_routing_nodes_L5_5000.csv" --edges "disaster_routing_edges_L5_50000.csv" --items "disaster_allocation_items_S5_2000.csv" --target "%TARGET%" --output "hasil_uji"
)
if errorlevel 1 echo Program berhenti karena ada kesalahan. Periksa pesan di atas.
echo.
pause
