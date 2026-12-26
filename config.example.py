# Настройки подключения к камере Tapo
# Скопируйте этот файл в config.py и впишите свои значения.

CAMERA_IP = "192.168.1.16"
CAMERA_USER = "admin"         # аккаунт камеры (задаётся в приложении Tapo)
CAMERA_PASSWORD = "password"  # пароль аккаунта камеры

# Tapo отдаёт поток по RTSP; stream1 — основной (HD), stream2 — субпоток (SD)
RTSP_URL = f"rtsp://{CAMERA_USER}:{CAMERA_PASSWORD}@{CAMERA_IP}:554/stream1"

# Как часто брать кадр на распознавание, секунды
FRAME_INTERVAL = 2.0

# Минимальная уверенность OCR (0..1), ниже — отбрасываем
MIN_CONFIDENCE = 0.35

# Куда сохранять снапшоты с распознанными номерами (пустая строка — не сохранять)
SNAPSHOT_DIR = "plates"

# Лог файла с распознанными номерами
LOG_FILE = "plates.log"
