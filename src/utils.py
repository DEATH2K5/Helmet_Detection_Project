"""Module cung cấp các hàm tiện ích đồ họa, thống kê và lưu trữ vi phạm."""

import os
import time
from datetime import datetime
from typing import Optional, Tuple
import cv2
import numpy as np


HELMET_CLASS_NAMES = {"helmet", "with_helmet", "with helmet", "with-helmet"}


class FPSCalculator:
    """Bộ tính toán và làm mượt chỉ số FPS thời gian thực."""

    def __init__(self, avg_frames: int = 20):
        self.avg_frames = avg_frames
        self.frame_times = []
        self.last_time = time.time()

    def update(self) -> float:
        current_time = time.time()
        delta = current_time - self.last_time
        self.last_time = current_time
        self.frame_times.append(delta)

        if len(self.frame_times) > self.avg_frames:
            self.frame_times.pop(0)

        mean_delta = sum(self.frame_times) / len(self.frame_times)
        return 1.0 / mean_delta if mean_delta > 0 else 0.0


def draw_detection_box(
    image: np.ndarray,
    box: Tuple[int, int, int, int],
    class_name: str,
    conf: float,
    track_id: Optional[int] = None,
) -> np.ndarray:
    """Vẽ bounding box thẩm mỹ cao với nền nhãn tương phản rõ nét."""
    x1, y1, x2, y2 = [int(v) for v in box]
    norm_class = str(class_name).strip().lower()

    # Màu sắc: Xanh lá (Có mũ), Đỏ đô (Không đội mũ / Mũ thời trang / Vi phạm)
    if norm_class in HELMET_CLASS_NAMES:
        box_color = (0, 200, 0)
    else:
        box_color = (0, 0, 220)

    # 1. Vẽ khung chữ nhật
    cv2.rectangle(image, (x1, y1), (x2, y2), box_color, 2)

    # 2. Tạo nội dung nhãn
    label = f"{class_name.upper()} {conf:.2f}"
    if track_id is not None:
        label = f"ID:{track_id} | " + label

    # 3. Vẽ khối background cho chữ
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.5
    font_thickness = 1
    (lbl_w, lbl_h), baseline = cv2.getTextSize(
        label, font, font_scale, font_thickness
    )

    lbl_y1 = max(y1 - lbl_h - 10, 0)
    lbl_y2 = lbl_y1 + lbl_h + 10
    lbl_x2 = x1 + lbl_w + 10

    cv2.rectangle(image, (x1, lbl_y1), (lbl_x2, lbl_y2), box_color, -1)
    cv2.putText(
        image,
        label,
        (x1 + 5, lbl_y2 - baseline - 3),
        font,
        font_scale,
        (255, 255, 255),
        font_thickness,
        cv2.LINE_AA,
    )

    return image


def save_violation_crop(
    image: np.ndarray,
    box: Tuple[int, int, int, int],
    save_dir: str = "evidence_photos",
) -> Optional[str]:
    """Cắt và lưu bằng chứng người vi phạm kèm mốc thời gian."""
    if image is None or image.size == 0:
        return None

    os.makedirs(save_dir, exist_ok=True)
    x1, y1, x2, y2 = [int(v) for v in box]
    h, w = image.shape[:2]

    # Mở rộng biên an toàn 15% để thấy rõ ngữ cảnh người lái
    pad_x = int(max(1, x2 - x1) * 0.15)
    pad_y = int(max(1, y2 - y1) * 0.15)

    nx1 = max(0, x1 - pad_x)
    ny1 = max(0, y1 - pad_y)
    nx2 = min(w, x2 + pad_x)
    ny2 = min(h, y2 + pad_y)

    if nx2 <= nx1 or ny2 <= ny1:
        return None

    crop = image[ny1:ny2, nx1:nx2]
    if crop.size == 0:
        return None

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
    file_path = os.path.join(save_dir, f"violation_{timestamp}.jpg")

    if cv2.imwrite(file_path, crop):
        return file_path
    return None