import json
import os
from ultralytics import YOLO


def resolve_trained_weights():
    for path in ["models/best.pt", "yolov8n.pt"]:
        if os.path.exists(path):
            return path
    return "yolov8n.pt"


def evaluate_model(data_yaml="data/data.yaml", imgsz=640, conf_thresh=0.40, iou_thresh=0.50):
    weights_path = resolve_trained_weights()
    model = YOLO(weights_path)
    metrics = model.val(
        data=data_yaml,
        imgsz=imgsz,
        conf=conf_thresh,
        iou=iou_thresh,
        split="test",
        save_json=True,
        plots=True,
    )

    summary = {
        "weights": weights_path,
        "map50": round(float(metrics.box.map50), 4),
        "map50_95": round(float(metrics.box.map), 4),
        "precision_mean": round(float(metrics.box.mp), 4),
        "recall_mean": round(float(metrics.box.mr), 4),
    }

    os.makedirs("runs/eval", exist_ok=True)
    with open("runs/eval/metrics_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    return summary


if __name__ == "__main__":
    result = evaluate_model()
    print(json.dumps(result, indent=2, ensure_ascii=False))