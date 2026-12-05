import argparse
import os
import cv2
from ultralytics import YOLO


def get_model_path(preferred_path=None):
    if preferred_path:
        if os.path.exists(preferred_path):
            return preferred_path
        raise FileNotFoundError(
            f"Không tìm thấy tệp trọng số: '{preferred_path}'."
        )
    for p in ["models/best.pt", "best.pt", "yolo11n.pt", "yolov8n.pt"]:
        if os.path.exists(p):
            return p
    return "yolo11n.pt"


def configure_model_labels(model):
    if hasattr(model, "names") and isinstance(model.names, dict) and len(model.names) == 3:
        model.names = {
            0: "Helmet",
            1: "No_Helmet",
            2: "Fashion_Cap",
        }
    return model


def test_on_image(model, image_path, output_path="runs/test_image_out.jpg", conf=0.40, iou=0.50, imgsz=640):
    if not image_path or not os.path.exists(image_path):
        print(f"[SKIP] Không tìm thấy ảnh kiểm thử: {image_path}")
        return None
    results = model.predict(source=image_path, conf=conf, iou=iou, imgsz=imgsz, verbose=False)
    annotated = results[0].plot()
    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    cv2.imwrite(output_path, annotated)
    print(f"[OK] Đã xuất ảnh kết quả tại: {output_path}")
    return output_path


def test_on_video(model, video_path, output_path="runs/test_video_out.mp4", conf=0.40, iou=0.50, imgsz=640):
    if not video_path or not os.path.exists(video_path):
        print(f"[SKIP] Không tìm thấy video kiểm thử: {video_path}")
        return None
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"[WARN] Không thể mở luồng video: {video_path}")
        return None

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if width <= 0 or height <= 0:
        cap.release()
        print(f"[WARN] Kích thước khung hình video không hợp lệ: {video_path}")
        return None

    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        results = model.track(
            frame,
            persist=True,
            tracker="bytetrack.yaml",
            conf=conf,
            iou=iou,
            imgsz=imgsz,
            verbose=False,
        )
        writer.write(results[0].plot())

    cap.release()
    writer.release()
    print(f"[OK] Đã xuất video kết quả tại: {output_path}")
    return output_path


def parse_args():
    parser = argparse.ArgumentParser(description="Kiểm thử mô hình trên ảnh và video (DAU ULTRA-ITS)")
    parser.add_argument("--weights", type=str, default=None, help="Đường dẫn file .pt")
    parser.add_argument("--image", type=str, default="cam_dau.jpg", help="Đường dẫn ảnh test")
    parser.add_argument("--video", type=str, default="traffic_demo.mp4", help="Đường dẫn video test")
    parser.add_argument("--imgsz", type=int, default=640, help="Kích thước ảnh suy luận")
    parser.add_argument("--conf", type=float, default=0.40, help="Ngưỡng confidence")
    parser.add_argument("--iou", type=float, default=0.50, help="Ngưỡng IoU")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    weights = get_model_path(args.weights)
    print(f"[INFO] Đang sử dụng trọng số: {weights}")
    model = configure_model_labels(YOLO(weights))
    img_out = test_on_image(model, args.image, conf=args.conf, iou=args.iou, imgsz=args.imgsz)
    vid_out = test_on_video(model, args.video, conf=args.conf, iou=args.iou, imgsz=args.imgsz)
    print("Image output:", img_out)
    print("Video output:", vid_out)