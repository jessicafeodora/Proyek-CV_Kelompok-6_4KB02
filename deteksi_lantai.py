import cv2
import numpy as np

from utils import (PencatatCSV, PenghitungFPS, normalisasi_cahaya,
                   buka_kamera, layar_kamera_kosong)

KAMERA_LIST = [0, 1, 2]
idx_kamera = 0
UKURAN = (640, 480)
FONT = cv2.FONT_HERSHEY_SIMPLEX
PAKAI_CLAHE = True
AUTO_KALIBRASI = True
ALPHA = 0.01              

WIN = "Deteksi Lantai - Kelompok 6"
cv2.namedWindow(WIN)

def _noop(x):
    pass

cv2.createTrackbar("Ambang Diff",  WIN, 40, 255, _noop)   # sensitivitas absdiff
cv2.createTrackbar("Ambang %",     WIN, 30, 100, _noop)   # batas persen kotor


def siapkan_gray(frame):
    """Konversi -> (opsional CLAHE) -> grayscale -> blur."""
    if PAKAI_CLAHE:
        frame = normalisasi_cahaya(frame)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return cv2.GaussianBlur(gray, (21, 21), 0)


def deteksi_genangan(frame):
    """Deteksi area genangan air via HSV: gelap (Value rendah) DAN
    saturasi rendah (air/refleksi cenderung abu-abu). Kembalikan mask."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    mask = cv2.inRange(hsv, (0, 0, 0), (180, 60, 90))     # gelap & tidak jenuh
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    return mask


cap = buka_kamera(KAMERA_LIST[idx_kamera])
reference = None
fps_meter = PenghitungFPS()
log = PencatatCSV("log_lantai.csv", ["waktu", "status", "persen_kotor", "persen_genangan"])
status_lama = None

print("SPASI=ganti kamera | R=patokan | C=CLAHE | A=auto-kalibrasi | Q=keluar")

while True:
    ret, frame = cap.read()

    if not ret:
        cv2.imshow(WIN, layar_kamera_kosong(KAMERA_LIST[idx_kamera]))
        k = cv2.waitKey(30) & 0xFF
        if k == ord(' '):
            cap.release()
            idx_kamera = (idx_kamera + 1) % len(KAMERA_LIST)
            cap = buka_kamera(KAMERA_LIST[idx_kamera])
            reference = None
        elif k == ord('q'):
            break
        continue

    frame = cv2.resize(frame, UKURAN)
    gray = siapkan_gray(frame)

    ambang_diff = max(1, cv2.getTrackbarPos("Ambang Diff", WIN))
    ambang_pct  = max(1, cv2.getTrackbarPos("Ambang %", WIN))

    if reference is not None:
        # ---- METODE INTI: absdiff -> threshold -> countNonZero ----
        selisih = cv2.absdiff(reference, gray)
        _, thresh = cv2.threshold(selisih, ambang_diff, 255, cv2.THRESH_BINARY)
        thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        piksel_kotor = cv2.countNonZero(thresh)
        total = thresh.shape[0] * thresh.shape[1]
        persen_kotor = piksel_kotor / total * 100

        # ---- PENINGKATAN: deteksi genangan HSV ----
        mask_air = deteksi_genangan(frame)
        persen_air = cv2.countNonZero(mask_air) / total * 100

        kotor = persen_kotor > ambang_pct
        ada_genangan = persen_air > 8
        if kotor or ada_genangan:
            label = "BUTUH DIBERSIHKAN"
            if ada_genangan:
                label += " (GENANGAN!)"
            status = f"{label} ({persen_kotor:.0f}%)"
            warna = (0, 0, 255)
            status_kode = "BUTUH_DIBERSIHKAN"
        else:
            status = f"BERSIH ({persen_kotor:.0f}%)"
            warna = (0, 255, 0)
            status_kode = "BERSIH"
            # ---- auto-kalibrasi: perbarui patokan saat bersih stabil ----
            if AUTO_KALIBRASI:
                reference = cv2.addWeighted(reference, 1 - ALPHA, gray, ALPHA, 0)

        cv2.putText(frame, status, (20, 40), FONT, 0.8, warna, 2)
        cv2.putText(frame, f"Genangan: {persen_air:.0f}%", (20, 70), FONT, 0.6, (0, 200, 255), 2)
        cv2.imshow("Area Kotor (putih)", thresh)
        cv2.imshow("Area Genangan (putih)", mask_air)

        # log hanya saat status berubah (hindari spam)
        if status_kode != status_lama:
            log.catat(status_kode, f"{persen_kotor:.0f}", f"{persen_air:.0f}")
            status_lama = status_kode
    else:
        cv2.putText(frame, "Tekan 'R' untuk ambil patokan lantai bersih",
                    (20, 40), FONT, 0.6, (0, 255, 255), 2)

    cv2.putText(frame, f"FPS:{fps_meter.update():.0f} CLAHE:{'ON' if PAKAI_CLAHE else 'OFF'} "
                       f"AUTO:{'ON' if AUTO_KALIBRASI else 'OFF'}",
                (20, UKURAN[1] - 40), FONT, 0.6, (0, 255, 0), 2)
    cv2.putText(frame, f"Kamera {KAMERA_LIST[idx_kamera]} | SPASI R C A Q",
                (15, UKURAN[1] - 15), FONT, 0.5, (255, 255, 255), 1)
    cv2.imshow(WIN, frame)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('r'):
        reference = gray.copy()
        status_lama = None
        print(">> Patokan lantai bersih tersimpan!")
    elif key == ord('c'):
        PAKAI_CLAHE = not PAKAI_CLAHE
    elif key == ord('a'):
        AUTO_KALIBRASI = not AUTO_KALIBRASI
    elif key == ord(' '):
        cap.release()
        idx_kamera = (idx_kamera + 1) % len(KAMERA_LIST)
        cap = buka_kamera(KAMERA_LIST[idx_kamera])
        reference = None
        print(f">> Pindah ke kamera {KAMERA_LIST[idx_kamera]}")
    elif key == ord('q'):
        break

log.tutup()
cap.release()
cv2.destroyAllWindows()
