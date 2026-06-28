import cv2

print("Tekan SPASI untuk lanjut, Q untuk keluar.")

for i in range(3):
    cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
    ok, _ = cap.read()
    if not ok:
        cap.release()
        continue
    print(f">> Menampilkan KAMERA {i}")
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        cv2.putText(frame, f"KAMERA {i}", (20, 45),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 255), 3)
        cv2.putText(frame, "SPASI = lanjut | Q = keluar", (20, 90),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.imshow("Cek Kamera", frame)
        k = cv2.waitKey(1) & 0xFF
        if k == ord(' '):
            break
        if k == ord('q'):
            cap.release(); cv2.destroyAllWindows(); exit()
    cap.release()

cv2.destroyAllWindows()
print("Selesai. Catat nomor kamera yang benar, lalu set di dashboard.")
