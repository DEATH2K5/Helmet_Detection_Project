"""
KỊCH BẢN HUẤN LUYỆN MÔ HÌNH YOLOV8
Sinh viên thực hiện: Dao Xuan Thanh
Học phần AIP202 - Khoa Công nghệ Thông tin - Đại học Kiến trúc Đà Nẵng
GVHD: TS. Đỗ Phúc Hảo
"""

import os
import shutil
import sys
import time
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from ultralytics import YOLO

console = Console()


def verify_dataset(yaml_path: str) -> bool:
    if not os.path.exists(yaml_path):
        console.print(
            f"[bold red]❌ Lỗi:[/bold red] Không tìm thấy file cấu hình '{yaml_path}'!",
            style="red",
        )
        return False
    return True


def run_training(
    data_cfg="data/helmet_data.yaml",
    epochs=30,
    batch_size=16,
    img_size=640,
    device="0",
):
    start_time = time.time()

    banner_text = (
        "[bold cyan]HỆ THỐNG HUẤN LUYỆN MÔ HÌNH NHẬN DIỆN MŨ BẢO HIỂM (YOLOV8)[/bold cyan]\n"
        "[italic white]Đồ án AIP202 | Sinh viên: Dao Xuan Thanh | Khoa CNTT - DAU[/italic white]\n"
        "[italic yellow]GVHD: TS. Đỗ Phúc Hảo[/italic yellow]"
    )
    console.print(Panel(banner_text, border_style="bright_blue", expand=False))

    if not verify_dataset(data_cfg):
        console.print(
            "[yellow]Gợi ý: Kiểm tra lại thư mục 'data/' và file 'helmet_data.yaml' trước khi train.[/yellow]"
        )
        sys.exit(1)

    param_table = Table(
        title="Bảng Cấu Hình Siêu Tham Số (Hyperparameters)",
        border_style="bright_yellow",
    )
    param_table.add_column("Tham số", style="cyan")
    param_table.add_column("Giá trị", style="magenta", justify="right")
    param_table.add_column("Ghi chú", style="green")

    param_table.add_row(
        "Mô hình nền", "yolov8n.pt", "Trọng số khởi tạo COCO pre-trained"
    )
    param_table.add_row("Dataset YAML", data_cfg, "Tập dữ liệu 2 nhãn")
    param_table.add_row("Epochs", str(epochs), "Số lượt duyệt toàn bộ dữ liệu")
    param_table.add_row("Batch Size", str(batch_size), "Số ảnh mỗi bước nạp")
    param_table.add_row(
        "Image Size", f"{img_size}x{img_size}", "Độ phân giải chuẩn hóa"
    )
    param_table.add_row(
        "Optimizer", "AdamW (lr=0.001)", "Bộ tối ưu trọng số thích nghi"
    )
    param_table.add_row(
        "Thiết bị",
        f"CUDA:{device}" if device != "cpu" else "CPU",
        "Phần cứng tính toán",
    )

    console.print(param_table)
    console.print(
        "\n[bold green]🚀 Đang khởi tạo mô hình YOLOv8n...[/bold green]"
    )
    model = YOLO("yolov8n.pt")

    try:
        console.print(
            "[bold yellow]⚡ Bắt đầu tiến trình huấn luyện...[/bold yellow]\n"
        )
        model.train(
            data=data_cfg,
            epochs=epochs,
            batch=batch_size,
            imgsz=img_size,
            optimizer="AdamW",
            lr0=0.001,
            weight_decay=0.0005,
            momentum=0.937,
            device=device,
            plots=True,
            save=True,
            project="runs/detect",
            name="helmet_training_exp",
            exist_ok=True,
        )

        mins, secs = divmod(time.time() - start_time, 60)
        weights_src = "runs/detect/helmet_training_exp/weights/best.pt"

        console.print("\n" + "=" * 60)
        console.print(
            Panel(
                f"[bold green]✔ TIẾN TRÌNH HUẤN LUYỆN HOÀN TẤT THÀNH CÔNG![/bold green]\n\n"
                f"⏱ Tổng thời gian chạy: [cyan]{int(mins)} phút {int(secs)} giây[/cyan]\n"
                f"📂 File weights tốt nhất: [yellow]{weights_src}[/yellow]\n"
                f"📊 Đồ thị Loss & PR Curve: [yellow]runs/detect/helmet_training_exp/[/yellow]",
                border_style="green",
            )
        )

        os.makedirs("models", exist_ok=True)
        if os.path.exists(weights_src):
            shutil.copy(weights_src, "models/best.pt")
            console.print(
                "[bold cyan]📦 Đã tự động sao chép 'best.pt' vào thư mục 'models/'![/bold cyan]\n"
            )

    except Exception as exc:
        console.print(
            f"[bold red]❌ Quá trình huấn luyện gặp sự cố:[/bold red] {exc}",
            style="red",
        )


if __name__ == "__main__":
    run_training()