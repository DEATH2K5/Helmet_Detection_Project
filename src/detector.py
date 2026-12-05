"""Module lõi chịu trách nhiệm nạp mô hình và thực hiện phát hiện đối tượng."""

from typing import Any, Dict, Tuple
import numpy as np
from ultralytics import YOLO
from src.utils import draw_detection_box, save_violation_crop


VIOLATION_LABELS = {"no_helmet", "no-helmet", "no helmet", "without_helmet", "fashion_cap", "fashion cap"}
HELMET_LABELS = {"helmet", "with_helmet", "with helmet"}


def _normalize_class_map(names: Any) -> Dict[int, str]:
    if isinstance(names, dict):
        return {int(k): str(v) for k, v in names.items()}
    if isinstance(names, (list, tuple)):
        return {int(i): str(v) for i, v in enumerate(names)}
    return {}


class HelmetDetector:
    """Bộ phát hiện mũ bảo hiểm và hành vi vi phạm giao thông bằng YOLO."""

    def __init__(self, model_path: str = "models/best.pt", normalize_3class: bool = False):
        """Khởi tạo detector với đường dẫn file weights."""
        self.model_path = model_path
        self.model = YOLO(model_path)
        self.classes: Dict[int, str] = _normalize_class_map(getattr(self.model, "names", {}))

        if normalize_3class and len(self.classes) == 3:
            self.classes = {
                0: "Helmet",
                1: "No_Helmet",
                2: "Fashion_Cap",
            }
            if hasattr(self.model, "names"):
                self.model.names = self.classes

    def process_image(
        self,
        image_input: np.ndarray,
        conf_threshold: float = 0.40,
        iou_threshold: float = 0.50,
        imgsz: int = 640,
        auto_save_violation: bool = False,
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        """Nhận diện trên một khung hình tĩnh."""
        annotated_image = image_input.copy()
        raw_results = self.model.predict(
            source=image_input,
            conf=conf_threshold,
            iou=iou_threshold,
            imgsz=imgsz,
            verbose=False,
        )[0]

        summary: Dict[str, Any] = {
            "helmet_count": 0,
            "violation_count": 0,
            "violations_saved": [],
            "boxes_info": [],
        }

        if raw_results.boxes is None or len(raw_results.boxes) == 0:
            return annotated_image, summary

        for box in raw_results.boxes:
            cls_id = int(box.cls[0].item())
            conf = float(box.conf[0].item())
            coords = tuple(map(int, box.xyxy[0].tolist()))
            class_name = self.classes.get(cls_id, str(cls_id))
            norm_label = class_name.strip().lower()

            if norm_label in HELMET_LABELS:
                summary["helmet_count"] += 1
            elif norm_label in VIOLATION_LABELS:
                summary["violation_count"] += 1
                if auto_save_violation:
                    saved_path = save_violation_crop(image_input, coords)
                    if saved_path:
                        summary["violations_saved"].append(saved_path)

            summary["boxes_info"].append(
                {
                    "class": class_name,
                    "confidence": conf,
                    "box": coords,
                }
            )

            # Vẽ hộp bao lên ảnh
            annotated_image = draw_detection_box(
                annotated_image, coords, class_name, conf
            )

        return annotated_image, summary