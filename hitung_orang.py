import cv2
import numpy as np

from utils import (CentroidTracker, PencatatCSV, PenghitungFPS,
                   normalisasi_cahaya, buka_kamera, layar_kamera_kosong)

#  Pengaturan awal 
KAMERA_LIST  = [0, 1, 2]
idx_kamera   = 0
GARIS_Y      = 250
AMBANG_ORANG = 10
UKURAN       = (640, 480)
FONT = cv2.FONT_HERSHEY_SIMPLEX
PAKAI_CLAHE  = True

WIN = "Penghitung Orang - Kelompok 6"
cv2.namedWindow(WIN)

#  GUI: trackbar untuk tuning real-time  
def _noop(x):
    pass

cv2.createTrackbar("Min Area", WIN, 1500, 8000, _noop)   # ukuran objek minimum
cv2.createTrackbar("Sensitif", WIN, 50, 100, _noop)      # varThreshold MOG2
cv2.createTrackbar("Garis Y",  WIN, GARIS_Y, UKURAN[1], _noop)


def buat_backsub(var_threshold=50):
    return cv2.createBackgroundSubtractorMOG2(
        history=500, varThreshold=var_threshold, detectShadows=True)


cap = buka_kamera(KAMERA_LIST[idx_kamera])
backsub = buat_backsub()
tracker = CentroidTracker(max_hilang=15, jarak_maks=60)
fps_meter = PenghitungFPS()
log = PencatatCSV("log_orang.csv", ["waktu", "kejadian", "id", "total_masuk"])

masuk = 0
keluar = 0
posisi_terakhir = {}     # id -> cy sebelumnya (untuk tahu arah lintasan)
sudah_panggil = False
sensitif_lama = 50

print("SPASI=ganti kamera | R=reset | C=toggle CLAHE | Q=keluar")

while True:
    ret, frame = cap.read()

    if not ret:
        cv2.imshow(WIN, layar_kamera_kosong(KAMERA_LIST[idx_kamera]))
        k = cv2.waitKey(30) & 0xFF
        if k == ord(' '):
            cap.release()
            idx_kamera = (idx_kamera + 1) % len(KAMERA_LIST)
            cap = buka_kamera(KAMERA_LIST[idx_kamera])
            backsub = buat_backsub(); tracker = CentroidTracker()
            posisi_terakhir = {}
        elif k == ord('q'):
            break
        continue

    frame = cv2.resize(frame, UKURAN)

    # PENINGKATAN: normalisasi cahaya sebelum deteksi  
    if PAKAI_CLAHE:
        frame_proses = normalisasi_cahaya(frame)
    else:
        frame_proses = frame

    #  baca nilai trackbar (GUI)  
    MIN_AREA = max(200, cv2.getTrackbarPos("Min Area", WIN))
    sensitif = max(5, cv2.getTrackbarPos("Sensitif", WIN))
    GARIS_Y  = cv2.getTrackbarPos("Garis Y", WIN)
    if sensitif != sensitif_lama:                      # bangun ulang MOG2 bila sensitivitas berubah
        backsub = buat_backsub(sensitif); sensitif_lama = sensitif

    # 1. Deteksi objek bergerak (Background Subtraction MOG2)
    fgmask = backsub.apply(frame_proses)
    _, fgmask = cv2.threshold(fgmask, 200, 255, cv2.THRESH_BINARY)  # buang bayangan abu-abu
    fgmask = cv2.morphologyEx(fgmask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    fgmask = cv2.dilate(fgmask, np.ones((5, 5), np.uint8), iterations=2)

    # 2. Kontur -> bounding box -> centroid
    contours, _ = cv2.findContours(fgmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    centroids = []
    for c in contours:
        if cv2.contourArea(c) < MIN_AREA:
            continue
        x, y, w, h = cv2.boundingRect(c)
        cx, cy = x + w // 2, y + h // 2
        centroids.append((cx, cy))
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

    # 3. Lacak objek ber-ID, hitung saat melewati garis
    objek = tracker.update(centroids)
    for oid, (cx, cy) in objek.items():
        cv2.circle(frame, (cx, cy), 4, (0, 0, 255), -1)
        cv2.putText(frame, f"ID {oid}", (cx - 10, cy - 10), FONT, 0.5, (255, 255, 0), 2)
        cy_lama = posisi_terakhir.get(oid)
        if cy_lama is not None:
            if cy_lama < GARIS_Y <= cy:          # atas -> bawah = MASUK
                masuk += 1
                log.catat("masuk", oid, masuk)
            elif cy_lama > GARIS_Y >= cy:         # bawah -> atas = KELUAR
                keluar += 1
                log.catat("keluar", oid, masuk)
        posisi_terakhir[oid] = cy

    # 4. Garis hitung + label arah
    cv2.line(frame, (0, GARIS_Y), (UKURAN[0], GARIS_Y), (255, 0, 0), 2)
    cv2.putText(frame, "^ KELUAR", (UKURAN[0] - 150, GARIS_Y - 12), FONT, 0.6, (200, 200, 0), 2)
    cv2.putText(frame, "v MASUK",  (UKURAN[0] - 150, GARIS_Y + 28), FONT, 0.6, (200, 200, 0), 2)

    # 5. Info hitungan + FPS
    cv2.putText(frame, f"Masuk: {masuk}  Keluar: {keluar}", (20, 40), FONT, 0.8, (0, 255, 255), 2)
    cv2.putText(frame, f"FPS: {fps_meter.update():.0f}  CLAHE: {'ON' if PAKAI_CLAHE else 'OFF'}",
                (20, UKURAN[1] - 40), FONT, 0.6, (0, 255, 0), 2)

    # 6. Logika cleaning service (dicatat sekali tiap melewati ambang)
    if masuk >= AMBANG_ORANG:
        cv2.putText(frame, "PANGGIL CLEANING SERVICE!", (20, 80), FONT, 0.8, (0, 0, 255), 2)
        if not sudah_panggil:
            log.catat("PANGGIL_CLEANING_SERVICE", "-", masuk)
            sudah_panggil = True

    # 7. Keterangan tombol
    cv2.putText(frame, f"Kamera {KAMERA_LIST[idx_kamera]} | SPASI=ganti R=reset C=CLAHE Q=keluar",
                (15, UKURAN[1] - 15), FONT, 0.5, (255, 255, 255), 1)

    cv2.imshow(WIN, frame)
    cv2.imshow("Deteksi Gerakan (MOG2)", fgmask)

    key = cv2.waitKey(30) & 0xFF
    if key == ord('r'):
        masuk = keluar = 0
        sudah_panggil = False
        tracker = CentroidTracker(); posisi_terakhir = {}
        print(">> Hitungan direset.")
    elif key == ord('c'):
        PAKAI_CLAHE = not PAKAI_CLAHE
    elif key == ord(' '):
        cap.release()
        idx_kamera = (idx_kamera + 1) % len(KAMERA_LIST)
        cap = buka_kamera(KAMERA_LIST[idx_kamera])
        backsub = buat_backsub(sensitif)
        tracker = CentroidTracker(); posisi_terakhir = {}
        masuk = keluar = 0; sudah_panggil = False
        print(f">> Pindah ke kamera {KAMERA_LIST[idx_kamera]}")
    elif key == ord('q'):
        break

log.tutup()
cap.release()
cv2.destroyAllWindows()
