# Pengukuran Latensi Backend

Pengukuran adalah waktu proses sisi server, bukan waktu jaringan. Skrip
melakukan lima pemanasan lalu 50 pengulangan untuk setiap skenario.

## Spesifikasi mesin

- OS: Windows 10, build 10.0.26300
- CPU: AMD64 Family 25 Model 124 Stepping 0
- CPU logical: 12
- Python: 3.11.9
- rdflib: 7.1.4

## Hasil

| Skenario | Median | P95 |
|---|---:|---:|
| Simple | 69.574 ms | 112.287 ms |
| Multi-rule | 245.901 ms | 334.099 ms |
| Large | 316.317 ms | 358.728 ms |

Semua skenario berada di bawah 1 detik. Optimasi tambahan tidak diperlukan.
