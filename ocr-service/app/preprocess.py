import numpy as np
from PIL import Image, ImageFilter


def preprocess_image(image: Image.Image) -> Image.Image:
    image = image.convert("L")
    image = _deskew(image)
    image = _adaptive_threshold(image)
    image = image.filter(ImageFilter.MedianFilter(size=3))
    return image


def _deskew(image: Image.Image) -> Image.Image:
    import math

    data = np.array(image)
    best_angle = 0.0
    best_score = -1.0

    for angle in np.arange(-15, 15.5, 0.5):
        rotated = image.rotate(angle, expand=True, fillcolor=255)
        arr = np.array(rotated)
        row_sums = arr.sum(axis=1).astype(float)
        score = float(np.var(row_sums))
        if score > best_score:
            best_score = score
            best_angle = float(angle)

    if abs(best_angle) > 0.5:
        image = image.rotate(best_angle, expand=True, fillcolor=255)
    return image


def _adaptive_threshold(image: Image.Image) -> Image.Image:
    arr = np.array(image, dtype=np.float32)
    # Local mean with 15px window
    from PIL import ImageFilter as IF
    blurred = image.filter(IF.BoxBlur(15))
    blur_arr = np.array(blurred, dtype=np.float32)
    binary = (arr > blur_arr - 10).astype(np.uint8) * 255
    return Image.fromarray(binary)
