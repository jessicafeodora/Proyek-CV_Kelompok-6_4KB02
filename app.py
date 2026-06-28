"""
============================================================
 KELOMPOK 6 - app.py
 GUI sederhana (Tkinter) sebagai DASHBOARD/peluncur sistem
 "Pengawasan Fasilitas Toilet Umum/MCK".

 Dari satu jendela, petugas dapat:
   * memilih nomor kamera,
   * menyalakan/mematikan normalisasi cahaya (CLAHE),
   * menjalankan Fungsi 1 (Penghitung Orang) atau
     Fungsi 2 (Deteksi Lantai),
   * mengecek kamera yang tersedia.

 Catatan: tiap modul OpenCV dijalankan sebagai proses terpisah
 supaya jendela video dan dashboard tidak saling mengunci.
============================================================
"""

import os
import sys
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox

DIR = os.path.dirname(os.path.abspath(__file__))


def jalankan(nama_file, kamera, clahe):
    """Jalankan modul OpenCV sebagai proses terpisah dengan argumen
    lingkungan (environment) untuk kamera & CLAHE."""
    path = os.path.join(DIR, nama_file)
    if not os.path.exists(path):
        messagebox.showerror("Error", f"File tidak ditemukan:\n{path}")
        return
    env = os.environ.copy()
    env["CV_KAMERA"] = str(kamera)
    env["CV_CLAHE"] = "1" if clahe else "0"
    subprocess.Popen([sys.executable, path], env=env)


def buat_gui():
    root = tk.Tk()
    root.title("Dashboard Pengawasan Toilet - Kelompok 6")
    root.geometry("430x360")
    root.resizable(False, False)

    ttk.Label(root, text="SISTEM PENGAWASAN FASILITAS TOILET / MCK",
              font=("Segoe UI", 11, "bold")).pack(pady=(16, 4))
    ttk.Label(root, text="Kelompok 6 - Computer Vision",
              font=("Segoe UI", 9)).pack()

    frm = ttk.Frame(root, padding=16)
    frm.pack(fill="x")

    ttk.Label(frm, text="Nomor Kamera:").grid(row=0, column=0, sticky="w", pady=6)
    kamera_var = tk.IntVar(value=0)
    ttk.Spinbox(frm, from_=0, to=5, textvariable=kamera_var, width=6).grid(
        row=0, column=1, sticky="w")

    clahe_var = tk.BooleanVar(value=True)
    ttk.Checkbutton(frm, text="Normalisasi cahaya (CLAHE) - tahan perubahan lampu",
                    variable=clahe_var).grid(row=1, column=0, columnspan=2,
                                             sticky="w", pady=6)

    ttk.Separator(root).pack(fill="x", padx=16, pady=8)

    btnfrm = ttk.Frame(root, padding=(16, 0))
    btnfrm.pack(fill="x")

    ttk.Button(btnfrm, text="1. Penghitung Orang (Bilik)",
               command=lambda: jalankan("hitung_orang.py",
                                        kamera_var.get(), clahe_var.get())
               ).pack(fill="x", pady=4)
    ttk.Button(btnfrm, text="2. Deteksi Lantai Kotor/Genangan",
               command=lambda: jalankan("deteksi_lantai.py",
                                        kamera_var.get(), clahe_var.get())
               ).pack(fill="x", pady=4)
    ttk.Button(btnfrm, text="Cek Kamera yang Tersedia",
               command=lambda: jalankan("cek_kamera.py",
                                        kamera_var.get(), clahe_var.get())
               ).pack(fill="x", pady=4)

    ttk.Label(root, text="Tutup jendela video dengan tombol Q.",
              font=("Segoe UI", 8), foreground="#666").pack(pady=10)

    root.mainloop()


if __name__ == "__main__":
    buat_gui()
