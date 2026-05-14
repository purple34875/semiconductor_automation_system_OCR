from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageOps


def load_image(image_path: str | Path) -> Image.Image:
    image = Image.open(image_path)
    image = ImageOps.exif_transpose(image)
    return image.convert("RGB")


def preprocess_image(image: Image.Image, grayscale: bool = False) -> Image.Image:
    if grayscale:
        return ImageOps.grayscale(image).convert("RGB")
    return image.copy()


def pil_to_ndarray(image: Image.Image) -> np.ndarray:
    return np.array(image)
