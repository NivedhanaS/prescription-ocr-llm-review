import pytesseract
import numpy as np
from dataclasses import dataclass
from typing import List


@dataclass
class OcrResult:
    #Container for OCR output: the raw text plus per-word confidence.
    text: str
    average_confidence: float
    low_confidence_words: List[str]


class OcrProvider:
    #Extracts text from a preprocessed image using Tesseract.

    def __init__(self, confidence_threshold: float = 60.0):
        self.confidence_threshold = confidence_threshold

    def extract_text(self, image: np.ndarray) -> OcrResult:
        """Run OCR on an already-preprocessed image array."""
        raw_text = pytesseract.image_to_string(image)

        data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
        confidences = [int(c) for c in data["conf"] if c not in ("-1", -1)]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

        low_confidence_words = [
            word for word, conf in zip(data["text"], data["conf"])
            if word.strip() and int(conf) != -1 and int(conf) < self.confidence_threshold
        ]

        return OcrResult(
            text=raw_text.strip(),
            average_confidence=round(avg_confidence, 2),
            low_confidence_words=low_confidence_words,
        )


if __name__ == "__main__":
    import sys
    sys.path.append(".")
    from preprocessing.image_preprocessor import ImagePreprocessor

    preprocessor = ImagePreprocessor()
    image = preprocessor.preprocess("fixtures/sample1.png")

    ocr = OcrProvider()
    result = ocr.extract_text(image)

    print("=== OCR TEXT ===")
    print(result.text)
    print()
    print(f"Average confidence: {result.average_confidence}")
    print(f"Low-confidence words: {result.low_confidence_words}")