import cv2
import numpy as np
from pathlib import Path


class ImagePreprocessor:
    #Applies preprocessing steps to prescription images to improve OCR accuracy.

    def __init__(self, target_width: int = 1200):
        self.target_width = target_width

    def preprocess(self, image_path: str) -> np.ndarray:
        #Run the full preprocessing pipeline on an image and return the result.
        img = cv2.imread(str(image_path))
        if img is None:
            raise ValueError(f"Could not read image: {image_path}")

        img = self._resize(img)
        img = self._to_grayscale(img)
        img = self._denoise(img)
        img = self._enhance_contrast(img)
        img = self._deskew(img)
        return img

    def _resize(self, img: np.ndarray) -> np.ndarray:
        h, w = img.shape[:2]
        if w == 0:
            return img
        scale = self.target_width / w
        return cv2.resize(img, (self.target_width, int(h * scale)))

    def _to_grayscale(self, img: np.ndarray) -> np.ndarray:
        if len(img.shape) == 2:
            return img
        return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    def _denoise(self, img: np.ndarray) -> np.ndarray:
        return cv2.fastNlMeansDenoising(img, h=10)

    def _enhance_contrast(self, img: np.ndarray) -> np.ndarray:
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        return clahe.apply(img)

    def _deskew(self, img: np.ndarray) -> np.ndarray:
        #Corrects mild rotation/skew in scanned documents.
        coords = np.column_stack(np.where(img < 128))
        if len(coords) == 0:
            return img
        angle = cv2.minAreaRect(coords)[-1]
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle
        # skip correction for tiny, likely-noise angles
        if abs(angle) < 0.5:
            return img
        (h, w) = img.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC,
                               borderMode=cv2.BORDER_REPLICATE)

    def save(self, img: np.ndarray, output_path: str):
        cv2.imwrite(str(output_path), img)


if __name__ == "__main__":
    preprocessor = ImagePreprocessor()
    result = preprocessor.preprocess("fixtures/sample1.png")
    output_path = Path("fixtures/sample1_preprocessed.png")
    preprocessor.save(result, output_path)
    print(f"Preprocessed image saved to: {output_path}")
    print(f"Shape: {result.shape}")