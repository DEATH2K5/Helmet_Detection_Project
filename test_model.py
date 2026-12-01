import os
import cv2
from ultralytics import YOLO

# 1. Đường dẫn file weights và ảnh test
MODEL_PATH = "models/best.pt"
TEST_IMAGE = "images (2).jpg"  # Thay bằng tên ảnh bạn muốn test
OUTPUT_DIR = "runs/test_result"

os.makedirs(OUTPUT_DIR, exist_ok=True)

if not os.path.exists(MODEL_PATH):
    print(f"❌ Không tìm thấy mô hình tại: {MODEL_PATH}")
    exit()

# 2. Khởi tạo mô hình
print("🚀 Đang tải mô hình YOLOv8...")
model = YOLO(MODEL_PATH)
print("✔ Danh sách nhãn huấn luyện:", model.names)

# 3. Chạy suy luận (Inference)
if os.path.exists(TEST_IMAGE):
    image = cv2.imread(TEST_IMAGE)
    results = model.predict(source=image, conf=0.20, iou=0.45, verbose=False)

    valid_count = 0
    violation_count = 0

    for box in results[0].boxes:
        cls_id = int(box.cls[0])
        conf = float(box.conf[0])
        cls_name = model.names[cls_id].lower()
        x1, y1, x2, y2 = map(int, box.xyxy[0])

        # Bỏ qua các nhãn phụ kiện không liên quan
        if cls_id in [1, 2, 3, 4, 5, 6, 8, 9, 10]:
            continue

        if cls_id == 0 or ("helmet" in cls_name and "no" not in cls_name):
            valid_count += 1
            color = (0, 255, 0)
            label = f"HOP LE: {conf:.2f}"
        elif cls_id == 7 or "no_helmet" in cls_name:
            violation_count += 1
            color = (0, 0, 255)
            label = f"VI PHAM: {conf:.2f}"
        else:
            continue

        cv2.rectangle(image, (x1, y1), (x2, y2), color, 2)
        cv2.putText(
            image,
            label,
            (x1, max(15, y1 - 6)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            color,
            2
        )

    out_path = os.path.join(OUTPUT_DIR, "result.jpg")
    cv2.imwrite(out_path, image)
    print(f"✔ Đã xử lý xong!")
    print(f"  - Có mũ bảo hiểm (Hợp lệ): {valid_count}")
    print(f"  - Không đội mũ (Vi phạm): {violation_count}")
    print(f"  - Ảnh kết quả lưu tại: {out_path}")
else:
    print(f"⚠️ Chưa tìm thấy file ảnh test: {TEST_IMAGE}")