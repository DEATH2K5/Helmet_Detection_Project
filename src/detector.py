"""Module lõi chịu trách nhiệm nạp mô hình và thực hiện phát hiện đối tượng."""

from typing import Any, Dict, List, Tuple
import cv2
import numpy as np
from src.utils import draw_detection_box, save_violation_crop
from ultralytics import YOLO


class HelmetDetector:

    def __init__(self, model_path: str = "models/best.pt"):
        """Khởi tạo detector với đường dẫn file weights."""
        self.model_path = model_path
        self.model = YOLO(model_path)
        self.classes = self.model.names

    def process_image(
        self,
        image_input: np.ndarray,
        conf_threshold: float = 0.45,
        iou_threshold: float = 0.5,
        auto_save_violation: bool = False,
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        """Nhận diện trên một khung hình tĩnh."""
        annotated_image = image_input.copy()
        raw_results = self.model.predict(
            source=image_input,
            conf=conf_threshold,
            iou=iou_threshold,
            verbose=False,
        )[0]

        summary = {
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
            class_name = self.classes.get(cls_id, "unknown")

            if class_name == "helmet":
                summary["helmet_count"] += 1
            elif class_name == "no-helmet":
                summary["violation_count"] += 1
                if auto_save_violation:
                    saved_path = save_violation_crop(image_input, coords)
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

