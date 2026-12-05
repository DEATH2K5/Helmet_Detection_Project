import os
import cv2
from ultralytics import YOLO


def get_model_path():
    for p in ["models/best.pt", "yolov8n.pt"]:
        if os.path.exists(p):
            return p
    return "yolov8n.pt"


def test_on_image(model, image_path, output_path="runs/test_image_out.jpg", conf=0.40, iou=0.50):
    if not os.path.exists(image_path):
        return None
    results = model.predict(source=image_path, conf=conf, iou=iou, imgsz=640, verbose=False)
    annotated = results[0].plot()
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    cv2.imwrite(output_path, annotated)
    return output_path


def test_on_video(model, video_path, output_path="runs/test_video_out.mp4", conf=0.40, iou=0.50):
    if not os.path.exists(video_path):
        return None
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return None

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        results = model.track(frame, persist=True, tracker="bytetrack.yaml", conf=conf, iou=iou, imgsz=640, verbose=False)
        writer.write(results[0].plot())

    cap.release()
    writer.release()
    return output_path


if __name__ == "__main__":
    weights = get_model_path()
    model = YOLO(weights)
    img_out = test_on_image(model, "cam_dau.jpg")
    vid_out = test_on_video(model, "traffic_demo.mp4")
    print("Image output:", img_out)
    print("Video output:", vid_out)