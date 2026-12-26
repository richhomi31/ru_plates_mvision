"""Распознавание российских номеров на кадре: EasyOCR + нормализация + валидация формата."""
import re

import easyocr

# Буквы, используемые в российских номерах (латинские аналоги кириллицы)
RU_LETTERS = "ABCEHKMOPTYX"

# Допустимые форматы: A123BC77, A123BC777 (обычный), такси/транзит и т.п.
PLATE_RE = re.compile(rf"^[{RU_LETTERS}]\d{{3}}[{RU_LETTERS}]{{2}}\d{{2,3}}$")

# Типичные путаницы OCR
CONFUSIONS = str.maketrans({
    "О": "O", "о": "O",  # кириллица
    "A": "A", "А": "A",
    "В": "B", "в": "B",
    "Е": "E", "е": "E",
    "К": "K", "к": "K",
    "М": "M", "м": "M",
    "Н": "H", "н": "H",
    "О": "O", "о": "O",
    "Р": "P", "р": "P",
    "С": "C", "с": "C",
    "Т": "T", "т": "T",
    "У": "Y", "у": "Y",
    "Х": "X", "х": "X",
    "|": "1", "I": "1", "l": "1",
    "S": "5", "s": "5",
    "Z": "2",
    "G": "6",
})


def normalize_text(text: str) -> str:
    """Чистим строку OCR: только буквы/цифры в верхнем регистре с заменой путаниц."""
    return "".join(ch.translate(CONFUSIONS) for ch in text.upper()
                   if ch.isalnum())


def extract_plate(text: str) -> str | None:
    """Из произвольной строки OCR достаём кандидат в номер и валидируем формат."""
    cleaned = normalize_text(text)
    # Ищем паттерн номера внутри строки (OCR может прочитать лишнее вокруг);
    # в позициях букв допускаем и цифры — исправим их ниже
    for m in re.finditer(rf"[{RU_LETTERS}0-9]\d{{3}}[{RU_LETTERS}0-9]{{2}}\d{{2,3}}", cleaned):
        cand = m.group(0)
        # В позициях букв не должно быть цифр и наоборот — чиним типовые замены
        fixed = list(cand)
        letter_fix = {"0": "O", "1": "A", "4": "A", "5": "B", "6": "B", "8": "B", "9": "B"}
        digit_fix = {"A": "4", "B": "8", "C": "0", "E": "8", "G": "6", "H": "4",
                     "I": "1", "K": "4", "M": "4", "O": "0", "P": "9", "S": "5",
                     "T": "7", "X": "4", "Y": "4", "Z": "2"}
        if cand[0] not in RU_LETTERS:
            fixed[0] = letter_fix.get(cand[0], "")
        for i in (4, 5):
            if cand[i] not in RU_LETTERS:
                fixed[i] = letter_fix.get(cand[i], "")
        for i in (1, 2, 3, *range(6, len(cand))):
            if cand[i] not in "0123456789":
                fixed[i] = digit_fix.get(cand[i], "")
        cand = "".join(fixed)
        if PLATE_RE.match(cand):
            return cand
    return None


class PlateRecognizer:
    """Ленивая обёртка над EasyOCR (модель грузится при первом вызове)."""

    def __init__(self, languages=("ru", "en"), gpu=False):
        self._reader = None
        self._languages = languages
        self._gpu = gpu

    def _load(self):
        if self._reader is None:
            self._reader = easyocr.Reader(list(self._languages), gpu=self._gpu)
        return self._reader

    def recognize(self, image, min_confidence=0.35):
        """Возвращает список словарей: plate, confidence, bbox, raw_text."""
        reader = self._load()
        results = reader.readtext(image, detail=1, paragraph=False)
        found = []
        for bbox, text, conf in results:
            if conf < min_confidence:
                continue
            plate = extract_plate(text)
            if plate:
                found.append({
                    "plate": plate,
                    "confidence": round(float(conf), 3),
                    "bbox": [int(p) for pt in bbox for p in pt],
                    "raw_text": text,
                })
        return found
