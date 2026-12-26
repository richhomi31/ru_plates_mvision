"""ANPR для камеры Tapo: читает RTSP-поток, распознаёт российские номера, логирует."""
import argparse
import datetime
import os
import sys
import time

# RTSP через TCP: UDP-поток нестабилен по Wi-Fi (потеря пакетов = обрыв)
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"

import cv2

import config
from anpr import PlateRecognizer


def log_plate(plate: str, confidence: float):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"{ts}\t{plate}\tconf={confidence}"
    print(line, flush=True)
    with open(config.LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def save_snapshot(frame, detection):
    if not config.SNAPSHOT_DIR:
        return
    os.makedirs(config.SNAPSHOT_DIR, exist_ok=True)
    x1, y1, x2, y2 = detection["bbox"][0], detection["bbox"][1], detection["bbox"][4], detection["bbox"][5]
    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
    cv2.putText(frame, f"{detection['plate']} {detection['confidence']:.2f}",
                (x1, max(y1 - 10, 20)), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(config.SNAPSHOT_DIR, f"{ts}_{detection['plate']}.jpg")
    cv2.imwrite(path, frame)


def open_stream(url: str) -> cv2.VideoCapture:
    cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
    cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 10000)
    if not cap.isOpened():
        raise RuntimeError(f"Не удалось открыть поток: {url}")
    return cap


def run_stream(url: str):
    recognizer = PlateRecognizer()
    seen = {}  # plate -> время последнего распознавания (для дедупликации)
    DEDUP_SECONDS = 60  # один и тот же номер логируем не чаще раза в минуту
    cap, last_frame_time = None, 0.0

    print(f"Подключаюсь к {url} ...", flush=True)
    while True:
        try:
            if cap is None:
                cap = open_stream(url)
                print("Поток открыт. Распознавание запущено.", flush=True)
            ok, frame = cap.read()
            if not ok:
                raise RuntimeError("Поток прервался")
            now = time.time()
            if now - last_frame_time < config.FRAME_INTERVAL:
                continue
            last_frame_time = now
            for det in recognizer.recognize(frame, config.MIN_CONFIDENCE):
                prev = seen.get(det["plate"])
                if prev is None or now - prev > DEDUP_SECONDS:
                    seen[det["plate"]] = now
                    log_plate(det["plate"], det["confidence"])
                    save_snapshot(frame.copy(), det)
        except KeyboardInterrupt:
            print("Остановлено пользователем.")
            break
        except Exception as e:
            print(f"Ошибка: {e}. Переподключение через 5 сек...", flush=True)
            time.sleep(5)
            if cap is not None:
                cap.release()
                cap = None
    if cap is not None:
        cap.release()


def run_image(path: str):
    frame = cv2.imread(path)
    if frame is None:
        sys.exit(f"Не могу прочитать файл: {path}")
    recognizer = PlateRecognizer()
    detections = recognizer.recognize(frame)
    if not detections:
        print("Номера не найдены.")
        return
    for det in detections:
        print(f"{det['plate']}  conf={det['confidence']}  (raw: {det['raw_text']!r})")
        log_plate(det["plate"], det["confidence"])
        save_snapshot(frame, det)
    out = "result.jpg"
    cv2.imwrite(out, frame)
    print(f"Размеченный кадр сохранён: {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Распознавание российских номеров с камеры Tapo")
    parser.add_argument("--image", metavar="FILE", help="распознать один кадр из файла (без камеры)")
    parser.add_argument("--url", metavar="RTSP_URL", help="переопределить URL потока")
    args = parser.parse_args()

    if args.image:
        run_image(args.image)
    else:
        run_stream(args.url or config.RTSP_URL)
