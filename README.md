# Sistem Pengawasan Fasilitas Toilet Umum/MCK — Kelompok 6

Prototipe Computer Vision berbasis OpenCV untuk pengawasan kebersihan
toilet/MCK di fasilitas publik (pasar/terminal desa).
**Slide presentasi:** [Klik di sini](https://canva.link/zactwq267hna6al)

## Modul
| File | Fungsi |
|------|--------|
| `app.py` | **GUI dashboard (Tkinter)** — peluncur semua modul, pilih kamera & CLAHE. |
| `hitung_orang.py` | **Fungsi 1** — penghitung orang masuk bilik (MOG2 + garis + centroid tracker ber-ID). Setelah 10 orang → "Panggil Cleaning Service". |
| `deteksi_lantai.py` | **Fungsi 2** — deteksi lantai kotor/tergenang (absdiff + threshold + countNonZero + deteksi genangan HSV). |
| `utils.py` | Modul bantu bersama: CLAHE, CentroidTracker, logging CSV, FPS, kamera. |
| `cek_kamera.py` | Pengecek nomor kamera yang tersedia. |

## Peningkatan / Optimisasi (di atas fungsi inti)
1. **Ketahanan cahaya (CLAHE)** — normalisasi pencahayaan; menurunkan
   alarm palsu ±32 poin persen saat lampu berubah drastis.
2. **Akurasi penghitungan** — *centroid tracker* ber-ID: satu orang
   dihitung sekali, mendukung hitung dua arah (masuk & keluar).
3. **GUI** — dashboard Tkinter + trackbar OpenCV untuk tuning real-time.
4. **Robust latar** — auto-kalibrasi patokan lantai (background adaptif).
5. **Deteksi genangan HSV** — membedakan genangan air dari sekadar kotor.
6. **Logging CSV** — `log_orang.csv` & `log_lantai.csv` (kejadian + waktu).

## Cara menjalankan
```bash
pip install -r requirements.txt
python app.py            # buka dashboard, atau:
python hitung_orang.py   # langsung Fungsi 1
python deteksi_lantai.py # langsung Fungsi 2
```
Tombol: `SPASI`=ganti kamera, `R`=reset/patokan, `C`=toggle CLAHE,
`A`=auto-kalibrasi (Fungsi 2), `Q`=keluar.

