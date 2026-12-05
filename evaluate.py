import argparse
import json
import os
from ultralytics import YOLO


def resolve_trained_weights(preferred_path=None):
    if preferred_path:
        if os.path.exists(preferred_path):
            return preferred_path
        raise FileNotFoundError(
            f"Không tìm thấy tệp trọng số '{preferred_path}'."
        )
    for path in ["models/best.pt", "best.pt", "yolo11n.pt", "yolov8n.pt"]:
        if os.path.exists(path):
            return path
    return "yolo11n.pt"


def resolve_data_yaml(data_yaml="data/data.yaml"):
    if data_yaml and os.path.exists(data_yaml):
        return data_yaml
    for candidate in [
        "data/helmet_data.yaml",
        "data/data.yaml",
        "data.yaml",
        "helmet_data.yaml",
    ]:
        if os.path.exists(candidate):
            return candidate
    raise FileNotFoundError(
        f"Không tìm thấy file cấu hình dataset '{data_yaml}'. Hãy kiểm tra lại thư mục data/."
    )


def evaluate_model(
    data_yaml="data/data.yaml",
    imgsz=640,
    conf_thresh=0.40,
    iou_thresh=0.50,
    weights=None,
    split="test",
):
    resolved_yaml = resolve_data_yaml(data_yaml)
    weights_path = resolve_trained_weights(weights)
    model = YOLO(weights_path)

    metrics = model.val(
        data=resolved_yaml,
        imgsz=imgsz,
        conf=conf_thresh,
        iou=iou_thresh,
        split=split,
        save_json=True,
        plots=True,
    )

    per_class = {}
    names = getattr(metrics, "names", None) or getattr(model, "names", {})
    ap50_arr = getattr(metrics.box, "ap50", None)
    p_arr = getattr(metrics.box, "p", None)
    r_arr = getattr(metrics.box, "r", None)

    if ap50_arr is not None:
        for idx, val in enumerate(ap50_arr):
            cls_name = (
                names.get(idx, str(idx))
                if isinstance(names, dict)
                else (names[idx] if isinstance(names, (list, tuple)) and idx < len(names) else str(idx))
            )
            per_class[str(cls_name)] = {
                "precision": round(float(p_arr[idx]), 4) if p_arr is not None and idx < len(p_arr) else None,
                "recall": round(float(r_arr[idx]), 4) if r_arr is not None and idx < len(r_arr) else None,
                "map50": round(float(val), 4),
            }

    summary = {
        "weights": weights_path,
        "data_yaml": resolved_yaml,
        "split": split,
        "imgsz": imgsz,
        "conf": conf_thresh,
        "iou": iou_thresh,
        "map50": round(float(metrics.box.map50), 4),
        "map50_95": round(float(metrics.box.map), 4),
        "precision_mean": round(float(metrics.box.mp), 4),
        "recall_mean": round(float(metrics.box.mr), 4),
        "per_class": per_class,
    }

    os.makedirs("runs/eval", exist_ok=True)
    out_json = "runs/eval/metrics_summary.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"[OK] Đã lưu tổng hợp chỉ số đánh giá tại: {out_json}")
    return summary


def parse_args():
    parser = argparse.ArgumentParser(description="Đánh giá mô hình YOLO11 trên tập kiểm thử")
    parser.add_argument("--data", type=str, default="data/data.yaml", help="Đường dẫn file .yaml")
    parser.add_argument("--weights", type=str, default=None, help="Đường dẫn trọng số .pt")
    parser.add_argument("--imgsz", type=int, default=640, help="Kích thước ảnh đánh giá")
    parser.add_argument("--conf", type=float, default=0.40, help="Ngưỡng confidence")
    parser.add_argument("--iou", type=float, default=0.50, help="Ngưỡng IoU")
    parser.add_argument("--split", type=str, default="test", help="Tập đánh giá (test / val)")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    result = evaluate_model(
        data_yaml=args.data,
        imgsz=args.imgsz,
        conf_thresh=args.conf,
        iou_thresh=args.iou,
        weights=args.weights,
        split=args.split,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))