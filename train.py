import argparse
import os
import shutil
from ultralytics import YOLO


def resolve_model_weights(preferred_weights: str | None = None) -> str:
    if preferred_weights and os.path.exists(preferred_weights):
        return preferred_weights

    candidates = ["models/best.pt", "best.pt", "yolov8n.pt", "yolo11n.pt"]
    for path in candidates:
        if os.path.exists(path):
            return path
    return "yolov8n.pt"


def resolve_data_yaml(data_yaml: str) -> str:
    if os.path.exists(data_yaml):
        return data_yaml

    fallback_candidates = ["data/helmet_data.yaml", "data/data.yaml", "data.yaml"]
    for path in fallback_candidates:
        if os.path.exists(path):
            return path

    raise FileNotFoundError(
        f"Không tìm thấy file cấu hình dataset ('{data_yaml}'). "
        "Hãy kiểm tra lại đường dẫn file .yaml trong thư mục data/."
    )


def train_traffic_model(
    data_yaml: str = "data/data.yaml",
    epochs: int = 50,
    imgsz: int = 640,
    batch_size: int = 16,
    project_dir: str = "runs/detect",
    run_name: str = "dau_ultra_its_train",
    weights: str | None = None,
    device: str | None = None,
    sync_root_best: bool = False,
):
    resolved_data = resolve_data_yaml(data_yaml)
    base_weights = resolve_model_weights(weights)

    os.makedirs("models", exist_ok=True)
    print(f"[INFO] Dataset YAML : {resolved_data}")
    print(f"[INFO] Base weights : {base_weights}")
    print(f"[INFO] Epochs/Imgsz/Batch: {epochs} / {imgsz} / {batch_size}")

    model = YOLO(base_weights)

    train_kwargs = {
        "data": resolved_data,
        "epochs": epochs,
        "imgsz": imgsz,
        "batch": batch_size,
        "optimizer": "AdamW",
        "lr0": 0.01,
        "lrf": 0.01,
        "mosaic": 1.0,
        "project": project_dir,
        "name": run_name,
        "exist_ok": True,
    }
    if device:
        train_kwargs["device"] = device

    results = model.train(**train_kwargs)

    best_candidate = os.path.join(project_dir, run_name, "weights", "best.pt")
    if os.path.exists(best_candidate):
        target_model = os.path.join("models", "best.pt")
        shutil.copy2(best_candidate, target_model)
        print(f"[INFO] Đã cập nhật trọng số tốt nhất tại: {target_model}")

        if sync_root_best:
            shutil.copy2(best_candidate, "best.pt")
            print("[INFO] Đã đồng bộ bản sao tại: best.pt")
    else:
        print(f"[WARN] Không tìm thấy {best_candidate} sau khi huấn luyện.")

    return results


def parse_args():
    parser = argparse.ArgumentParser(
        description="Huấn luyện mô hình phát hiện vi phạm mũ bảo hiểm (DAU ULTRA-ITS)"
    )
    parser.add_argument("--data", type=str, default="data/data.yaml", help="Đường dẫn file data.yaml")
    parser.add_argument("--epochs", type=int, default=50, help="Số epoch huấn luyện")
    parser.add_argument("--imgsz", type=int, default=640, help="Kích thước ảnh đầu vào")
    parser.add_argument("--batch", type=int, default=16, help="Batch size")
    parser.add_argument("--project", type=str, default="runs/detect", help="Thư mục lưu kết quả")
    parser.add_argument("--name", type=str, default="dau_ultra_its_train", help="Tên lần chạy")
    parser.add_argument("--weights", type=str, default=None, help="File trọng số khởi tạo (tùy chọn)")
    parser.add_argument("--device", type=str, default=None, help="Thiết bị chạy, vd: 0 hoặc cpu")
    parser.add_argument(
        "--sync-root-best",
        action="store_true",
        help="Copy best.pt ra thư mục gốc ngoài models/best.pt",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    train_traffic_model(
        data_yaml=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch_size=args.batch,
        project_dir=args.project,
        run_name=args.name,
        weights=args.weights,
        device=args.device,
        sync_root_best=args.sync_root_best,
    )