from __future__ import annotations

import os
from typing import Any

import numpy as np

from config.settings import Settings, get_settings


class PaddleOCRClient:
    _engine = None

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def _build_engine(self):
        os.environ["PADDLE_PDX_MODEL_SOURCE"] = self.settings.ocr_model_source
        if self.settings.ocr_skip_host_check:
            os.environ["DISABLE_MODEL_SOURCE_CHECK"] = "True"

        from paddleocr import PaddleOCR

        kwargs: dict[str, Any] = {
            "lang": "korean",
            "ocr_version": "PP-OCRv5",
            "use_doc_orientation_classify": False,
            "use_doc_unwarping": False,
            "use_textline_orientation": False,
            "device": self.settings.ocr_device,
        }

        if self.settings.text_detection_model_name:
            kwargs["text_detection_model_name"] = self.settings.text_detection_model_name
        if self.settings.text_detection_model_dir:
            kwargs["text_detection_model_dir"] = str(self.settings.text_detection_model_dir)
        if self.settings.text_recognition_model_name:
            kwargs["text_recognition_model_name"] = self.settings.text_recognition_model_name
        if self.settings.text_recognition_model_dir:
            kwargs["text_recognition_model_dir"] = str(self.settings.text_recognition_model_dir)

        return PaddleOCR(**kwargs)

    def get_engine(self):
        if self.__class__._engine is None:
            self.__class__._engine = self._build_engine()
        return self.__class__._engine

    @staticmethod
    def _is_likely_blank(image_array: np.ndarray) -> bool:
        if image_array.size == 0:
            return True
        return float(image_array.mean()) > 250 and float(image_array.std()) < 5

    @staticmethod
    def _merge_boxes(boxes: list[list[int]] | list[list[float]]) -> list[int] | None:
        valid_boxes = [box for box in boxes if len(box) == 4]
        if not valid_boxes:
            return None
        x1 = min(int(box[0]) for box in valid_boxes)
        y1 = min(int(box[1]) for box in valid_boxes)
        x2 = max(int(box[2]) for box in valid_boxes)
        y2 = max(int(box[3]) for box in valid_boxes)
        return [x1, y1, x2, y2]

    @staticmethod
    def _offset_bbox(local_bbox: list[int] | None, cell_bbox: list[int]) -> list[int] | None:
        if local_bbox is None or len(local_bbox) != 4:
            return None
        return [
            int(cell_bbox[0] + local_bbox[0]),
            int(cell_bbox[1] + local_bbox[1]),
            int(cell_bbox[0] + local_bbox[2]),
            int(cell_bbox[1] + local_bbox[3]),
        ]

    def predict_cells(self, cells: list[dict]) -> list[dict]:
        engine = self.get_engine()
        predictions: list[dict] = []

        for cell in cells:
            image_array = cell["cell_image_array"]
            base = {key: value for key, value in cell.items() if key != "cell_image_array"}

            if self._is_likely_blank(image_array):
                base.update(
                    {
                        "raw_text": "",
                        "confidence": 0.0,
                        "bbox_text": None,
                        "bbox_text_abs": None,
                        "ocr_items": [],
                    }
                )
                predictions.append(base)
                continue

            try:
                results = engine.predict(image_array)
                result_obj = results[0] if results else None
                payload = result_obj.json if result_obj is not None else {}
                res = payload.get("res", {}) if isinstance(payload, dict) else {}

                rec_texts = [str(text).strip() for text in (res.get("rec_texts") or []) if str(text).strip()]
                rec_scores = [float(score) for score in (res.get("rec_scores") or [])]
                rec_boxes = [list(map(int, box)) for box in (res.get("rec_boxes") or []) if len(box) == 4]

                raw_text = " ".join(rec_texts)
                confidence = float(sum(rec_scores) / len(rec_scores)) if rec_scores else 0.0
                bbox_text = self._merge_boxes(rec_boxes)

                base.update(
                    {
                        "raw_text": raw_text,
                        "confidence": confidence,
                        "bbox_text": bbox_text,
                        "bbox_text_abs": self._offset_bbox(bbox_text, base["bbox_cell"]),
                        "ocr_items": [
                            {"text": text, "score": score, "bbox": box}
                            for text, score, box in zip(rec_texts, rec_scores, rec_boxes)
                        ],
                    }
                )
            except Exception as exc:
                base.update(
                    {
                        "raw_text": "",
                        "confidence": 0.0,
                        "bbox_text": None,
                        "bbox_text_abs": None,
                        "ocr_items": [],
                        "ocr_error": str(exc),
                    }
                )

            predictions.append(base)

        return predictions
