from __future__ import annotations

from PIL import Image


def crop_table_region(image: Image.Image) -> dict:
    width, height = image.size
    table_bbox = [0, 0, width, height]
    table_image = image.crop(tuple(table_bbox))

    return {
        "table_image": table_image,
        "table_bbox": table_bbox,
        "table_size": [table_image.width, table_image.height],
        "original_size": [width, height],
    }
