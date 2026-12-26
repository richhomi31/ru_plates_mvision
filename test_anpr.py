"""Генерирует тестовое изображение с российским номером и прогоняет распознавание."""
import cv2
import numpy as np

from anpr import PlateRecognizer, extract_plate


def make_plate_image(plate="A123BC77", size=(640, 200)):
    img = np.full((size[1], size[0], 3), 255, dtype=np.uint8)
    # Белый прямоугольник номера с чёрной рамкой
    cv2.rectangle(img, (10, 10), (size[0] - 10, size[1] - 10), (0, 0, 0), 3)
    font = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(img, plate, (40, size[1] // 2 + 40), font, 2.2, (0, 0, 0), 4, cv2.LINE_AA)
    # "Флаг" региона справа
    cv2.rectangle(img, (size[0] - 120, 10), (size[0] - 10, size[1] - 10), (200, 180, 0), -1)
    return img


if __name__ == "__main__":
    # 1) Проверка нормализации на типовых ошибках OCR
    assert extract_plate("А123ВС77") == "A123BC77"
    assert extract_plate("O1236C77") == "O123BC77"
    assert extract_plate("** A123BC 777 **") == "A123BC777"
    assert extract_plate("привет") is None
    print("Тесты нормализации пройдены.")

    # 2) Синтетический кадр
    img = make_plate_image("A123BC77")
    cv2.imwrite("test_plate.jpg", img)
    found = PlateRecognizer().recognize(img)
    for det in found:
        print(f"Распознано: {det['plate']} conf={det['confidence']} raw={det['raw_text']!r}")
    if not any(d["plate"] == "A123BC77" for d in found):
        print("ВНИМАНИЕ: синтетический номер не распознан (проверьте тест глазами).")
    print("Синтетический кадр: test_plate.jpg")
