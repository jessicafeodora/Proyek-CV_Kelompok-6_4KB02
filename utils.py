"""
============================================================
 KELOMPOK 6 - utils.py
 Modul bantu (shared) untuk kedua program inti:
   - hitung_orang.py
   - deteksi_lantai.py

 Berisi fitur tambahan / optimisasi:
   1. normalisasi_cahaya()  -> CLAHE, membuat deteksi tahan
      terhadap perubahan pencahayaan (Zuiderveld, 1994).
   2. CentroidTracker        -> pelacak objek ber-ID supaya
      orang tidak terhitung dua kali (Rosebrock, 2018).
   3. PencatatCSV            -> logging kejadian + timestamp.
   4. PenghitungFPS          -> ukur kinerja real-time.
   5. buka_kamera()          -> pembuka kamera lintas-OS.
============================================================
"""

import cv2
import csv
import os
import time
from collections import OrderedDict
from datetime import datetime

import numpy as np


# ------------------------------------------------------------------
# 1. NORMALISASI CAHAYA (CLAHE) -- ketahanan terhadap perubahan cahaya
# ------------------------------------------------------------------
# Objek CLAHE dibuat sekali lalu dipakai ulang agar efisien.
_clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))


def normalisasi_cahaya(frame_bgr):
    """Menyetarakan kontras/pencahayaan sebuah frame BGR.

    Caranya: konversi ke ruang warna LAB, terapkan CLAHE hanya pada
    kanal L (luminance) sehingga warna tidak berubah, lalu gabung lagi.
    Hasilnya membuat ambang deteksi lebih stabil saat lampu toilet
    redup / silau. (Zuiderveld, 1994; OpenCV, 2024)
    """
    lab = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    l = _clahe.apply(l)
    lab = cv2.merge((l, a, b))
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


# ------------------------------------------------------------------
# 2. CENTROID TRACKER -- penghitungan akurat tanpa dobel
# ------------------------------------------------------------------
class CentroidTracker:
    """Pelacak objek sederhana berbasis jarak Euclidean antar-centroid.

    Setiap objek diberi ID unik. Dengan ID ini, satu orang hanya
    dihitung satu kali ketika melewati garis -- jauh lebih akurat
    daripada mencocokkan centroid frame-ke-frame secara manual.
    (Rosebrock, 2018)
    """

    def __init__(self, max_hilang=15, jarak_maks=60):
        self.next_id = 0
        self.objects = OrderedDict()      # id -> (cx, cy)
        self.hilang = OrderedDict()       # id -> berapa frame tak terlihat
        self.max_hilang = max_hilang
        self.jarak_maks = jarak_maks

    def _daftar(self, centroid):
        self.objects[self.next_id] = centroid
        self.hilang[self.next_id] = 0
        self.next_id += 1

    def _hapus(self, oid):
        del self.objects[oid]
        del self.hilang[oid]

    def update(self, centroids):
        """Terima daftar centroid (cx, cy) frame ini, kembalikan
        dict {id: (cx, cy)} objek yang sedang terlacak."""
        if len(centroids) == 0:
            for oid in list(self.hilang.keys()):
                self.hilang[oid] += 1
                if self.hilang[oid] > self.max_hilang:
                    self._hapus(oid)
            return self.objects

        if len(self.objects) == 0:
            for c in centroids:
                self._daftar(c)
            return self.objects

        ids = list(self.objects.keys())
        objek = list(self.objects.values())

        # matriks jarak antara objek lama vs centroid baru
        D = np.linalg.norm(
            np.array(objek)[:, None] - np.array(centroids)[None, :], axis=2
        )

        baris = D.min(axis=1).argsort()
        kolom = D.argmin(axis=1)[baris]

        baris_dipakai, kolom_dipakai = set(), set()
        for r, c in zip(baris, kolom):
            if r in baris_dipakai or c in kolom_dipakai:
                continue
            if D[r, c] > self.jarak_maks:
                continue
            oid = ids[r]
            self.objects[oid] = centroids[c]
            self.hilang[oid] = 0
            baris_dipakai.add(r)
            kolom_dipakai.add(c)

        # objek lama yang tak terpasangkan -> tambah counter hilang
        for r in set(range(D.shape[0])) - baris_dipakai:
            oid = ids[r]
            self.hilang[oid] += 1
            if self.hilang[oid] > self.max_hilang:
                self._hapus(oid)

        # centroid baru yang tak terpasangkan -> objek baru
        for c in set(range(D.shape[1])) - kolom_dipakai:
            self._daftar(centroids[c])

        return self.objects


# ------------------------------------------------------------------
# 3. LOGGING CSV -- catat kejadian beserta waktu
# ------------------------------------------------------------------
class PencatatCSV:
    """Menulis baris kejadian ke file .csv (dibuat header otomatis)."""

    def __init__(self, nama_file, header):
        self.nama_file = nama_file
        baru = not os.path.exists(nama_file)
        self.f = open(nama_file, "a", newline="", encoding="utf-8")
        self.writer = csv.writer(self.f)
        if baru:
            self.writer.writerow(header)
            self.f.flush()

    def catat(self, *kolom):
        waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.writer.writerow([waktu, *kolom])
        self.f.flush()

    def tutup(self):
        try:
            self.f.close()
        except Exception:
            pass


# ------------------------------------------------------------------
# 4. PENGHITUNG FPS -- bukti kinerja real-time
# ------------------------------------------------------------------
class PenghitungFPS:
    def __init__(self, smoothing=0.9):
        self.prev = time.time()
        self.fps = 0.0
        self.s = smoothing

    def update(self):
        sekarang = time.time()
        dt = sekarang - self.prev
        self.prev = sekarang
        if dt > 0:
            fps_now = 1.0 / dt
            self.fps = self.s * self.fps + (1 - self.s) * fps_now
        return self.fps


# ------------------------------------------------------------------
# 5. PEMBUKA KAMERA lintas-OS
# ------------------------------------------------------------------
def buka_kamera(indeks):
    """Membuka kamera. Di Windows pakai CAP_DSHOW agar lebih stabil."""
    if os.name == "nt":
        cap = cv2.VideoCapture(indeks, cv2.CAP_DSHOW)
    else:
        cap = cv2.VideoCapture(indeks)
    return cap


def layar_kamera_kosong(indeks):
    """Frame hitam berisi pesan ketika kamera tidak memberi gambar."""
    kosong = np.zeros((480, 640, 3), np.uint8)
    cv2.putText(kosong, f"Kamera {indeks} tidak ada", (70, 220),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
    cv2.putText(kosong, "SPASI = ganti kamera  |  Q = keluar", (40, 260),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    return kosong
