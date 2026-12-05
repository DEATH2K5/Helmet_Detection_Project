import argparse
import os
import shutil
import sys
from ultralytics import YOLO


def resolve_weights(preferred_weights: str | None = None) -> str:
    """Chọn trọng số khởi tạo phù hợp theo thứ tự ưu tiên."""
    if preferred_weights:
        if os.path.exists(preferred_weights):
            return preferred_weights
        raise FileNotFoundError(f"Không tìm thấy file trọng số chỉ định: {preferred_weights}")

    candidates = [
        "models/best.pt",
        "best.pt",
        "yolo11n.pt",
        "yolo11s.pt",
        "yolov8n.pt",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path

    return "yolo11n.pt"


def resolve_data_yaml(data_yaml: str) -> str:
    """Tìm và xác thực file cấu hình dataset (.yaml)."""
    if os.path.exists(data_yaml):
        return data_yaml

    fallbacks = [
        "data/helmet_data.yaml",
        "data/data.yaml",
        "data.yaml",
        "helmet_data.yaml",
    ]
    for path in fallbacks:
        if os.path.exists(path):
            return path

    raise FileNotFoundError(
        f"Không tìm thấy file cấu hình dataset '{data_yaml}'. "
        "Hãy kiểm tra lại file .yaml trong thư mục data/."
    )


def sync_best_weights(run_best_path: str, sync_root: bool = True) -> str | None:
    """Đồng bộ best.pt về models/best.pt và tùy chọn đồng bộ ra thư mục gốc."""
    if not os.path.exists(run_best_path):
        print(f"[WARN] Không tìm thấy file weights sau khi train: {run_best_path}")
        return None

    os.makedirs("models", exist_ok=True)
    models_best_path = os.path.join("models", "best.pt")
    shutil.copy2(run_best_path, models_best_path)
    print(f"[OK] Đã lưu trọng số tốt nhất tại: {models_best_path}")

    if sync_root:
        root_best_path = "best.pt"
        shutil.copy2(run_best_path, root_best_path)
        print(f"[OK] Đã đồng bộ bản sao tại: {root_best_path}")

    return models_best_path


def train_model(
    data_yaml: str = "data/data.yaml",
    epochs: int = 50,
    imgsz: int = 640,
    batch_size: int = 16,
    lr0: float = 0.01,
    lrf: float = 0.01,
    mosaic: float = 1.0,
    optimizer: str = "AdamW",
    project_dir: str = "runs/detect",
    run_name: str = "dau_ultra_its_train",
    weights: str | None = None,
    device: str | None = None,
    workers: int = 4,
    sync_root: bool = True,
):
    """Huấn luyện mô hình phát hiện mũ bảo hiểm / vi phạm giao thông."""
    resolved_data = resolve_data_yaml(data_yaml)
    selected_weights = resolve_weights(weights)
    os.makedirs(os.path.join(project_dir, run_name), exist_ok=True)

    print("==========================================")
    print(" BẮT ĐẦU HUẤN LUYỆN MÔ HÌNH YOLO11")
    print("==========================================")
    print(f"Dataset YAML : {resolved_data}")
    print(f"Weights đầu  : {selected_weights}")
    print(f"Epochs       : {epochs}")
    print(f"Img size     : {imgsz}")
    print(f"Batch size   : {batch_size}")
    print(f"Optimizer    : {optimizer} (lr0={lr0}, lrf={lrf})")
    print(f"Mosaic       : {mosaic}")
    print(f"Output dir   : {os.path.join(project_dir, run_name)}")
    print("==========================================")

    model = YOLO(selected_weights)

    train_args = {
        "data": resolved_data,
        "epochs": epochs,
        "imgsz": imgsz,
        "batch": batch_size,
        "lr0": lr0,
        "lrf": lrf,
        "mosaic": mosaic,
        "optimizer": optimizer,
        "project": project_dir,
        "name": run_name,
        "workers": workers,
        "exist_ok": True,
    }
    if device is not None and str(device).strip() != "":
        train_args["device"] = device

    results = model.train(**train_args)

    run_best_path = os.path.join(project_dir, run_name, "weights", "best.pt")
    sync_best_weights(run_best_path, sync_root=sync_root)

    print("[DONE] Hoàn tất quá trình huấn luyện.")
    return results


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Huấn luyện mô hình phát hiện mũ bảo hiểm (DAU ULTRA-ITS)"
    )
    parser.add_argument("--data", type=str, default="data/data.yaml", help="Đường dẫn file .yaml")
    parser.add_argument("--epochs", type=int, default=50, help="Số epoch")
    parser.add_argument("--imgsz", type=int, default=640, help="Kích thước ảnh huấn luyện")
    parser.add_argument("--batch", type=int, default=16, help="Kích thước batch")
    parser.add_argument("--lr0", type=float, default=0.01, help="Learning rate ban đầu")
    parser.add_argument("--lrf", type=float, default=0.01, help="Learning rate cuối")
    parser.add_argument("--mosaic", type=float, default=1.0, help="Tỷ lệ mosaic augmentation")
    parser.add_argument("--optimizer", type=str, default="AdamW", help="Bộ tối ưu (AdamW, SGD, Adam...)")
    parser.add_argument("--project", type=str, default="runs/detect", help="Thư mục lưu project")
    parser.add_argument("--name", type=str, default="dau_ultra_its_train", help="Tên run")
    parser.add_argument("--weights", type=str, default=None, help="Đường dẫn file .pt khởi tạo")
    parser.add_argument("--device", type=str, default=None, help="Thiết bị chạy (vd: 0, cpu)")
    parser.add_argument("--workers", type=int, default=4, help="Số luồng dataloader")
    parser.add_argument(
        "--no-sync-root",
        action="store_true",
        help="Không copy best.pt ra thư mục gốc ngoài models/best.pt",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        train_model(
            data_yaml=args.data,
            epochs=args.epochs,
            imgsz=args.imgsz,
            batch_size=args.batch,
            lr0=args.lr0,
            lrf=args.lrf,
            mosaic=args.mosaic,
            optimizer=args.optimizer,
            project_dir=args.project,
            run_name=args.name,
            weights=args.weights,
            device=args.device,
            workers=args.workers,
            sync_root=not args.no_sync_root,
        )
        return 0
    except FileNotFoundError as exc:
        print(f"[ERROR] {exc}")
        return 1
    except Exception as exc:
        print(f"[ERROR] Lỗi trong quá trình huấn luyện: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())