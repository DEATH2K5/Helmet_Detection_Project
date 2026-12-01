"""
KỊCH BẢN ĐÁNH GIÁ ĐỊNH LƯỢNG MÔ HÌNH VÀ TỰ ĐỘNG XUẤT BÁO CÁO KHOA HỌC
Sinh viên thực hiện: Dao Xuan Thanh | Học phần AIP202 - DAU
GVHD: TS. Đỗ Phúc Hảo
"""

import os
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from rich.console import Console
from rich.table import Table
from ultralytics import YOLO

console = Console()


def plot_metrics_chart(metrics_data, output_path="evaluation_metrics.png"):
    sns.set_theme(style="whitegrid")
    df = pd.DataFrame(metrics_data)

    plt.figure(figsize=(9, 5))
    palette = ["#3b82f6", "#10b981", "#f59e0b", "#ef4444"]
    barplot = sns.barplot(
        x="Chỉ số",
        y="Giá trị (%)",
        hue="Chỉ số",
        data=df,
        palette=palette,
        legend=False,
    )

    for p in barplot.patches:
        barplot.annotate(
            f"{p.get_height():.1f}%",
            (p.get_x() + p.get_width() / 2.0, p.get_height()),
            ha="center",
            va="center",
            xytext=(0, 7),
            textcoords="offset points",
            fontweight="bold",
        )

    plt.title(
        "ĐÁNH GIÁ HIỆU NĂNG MÔ HÌNH TRÊN TẬP KIỂM THỬ ĐỘC LẬP",
        fontsize=13,
        pad=15,
    )
    plt.ylim(0, 105)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close()
    console.print(
        f"[green]✔ Đã lưu biểu đồ định lượng tại:[/green] [yellow]{output_path}[/yellow]"
    )


def export_latex_table(
    precision, recall, map50, map95, filepath="metrics_table.tex"
):
    latex_code = f"""\\begin{{table}}[H]
\\centering
\\caption{{Kết quả đánh giá định lượng mô hình YOLOv8n trên tập kiểm thử độc lập.}}
\\label{{tab:ketqua_thucte}}
\\begin{{tabular*}}{{\\textwidth}}{{@{{\\extracolsep{{\\fill}}}}>{{\\bfseries\\color{{daunavy}}}}l cccc}}
\\toprule
\\rowcolor{{gray100}}\\bfseries\\color{{daunavy}}Mô hình & \\bfseries\\color{{daumaroon}}Precision & \\bfseries\\color{{daumaroon}}Recall & \\bfseries\\color{{daumaroon}}mAP@50 & \\bfseries\\color{{daumaroon}}mAP@50-95 \\\\
\\midrule
YOLOv8n (Đề xuất) & {precision:.1f}\\% & {recall:.1f}\\% & {map50:.1f}\\% & {map95:.1f}\\% \\\\
\\bottomrule
\\end{{tabular*}}
\\end{{table}}
"""
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(latex_code)
    console.print(
        f"[green]✔ Đã xuất mã bảng LaTeX tại:[/green] [yellow]{filepath}[/yellow]"
    )


def main(weights_path="models/best.pt", data_path="data/helmet_data.yaml"):
    if not os.path.exists(weights_path) or os.path.getsize(weights_path) == 0:
        weights_path = "yolov8n.pt"

    console.print(
        f"[bold cyan]🔍 Bắt đầu kiểm định mô hình:[/bold cyan] [yellow]{weights_path}[/yellow]"
    )
    model = YOLO(weights_path)

    metrics = model.val(
        data=data_path, split="test", imgsz=640, device="0", verbose=False
    )

    p = metrics.box.mp * 100
    r = metrics.box.mr * 100
    map50 = metrics.box.map50 * 100
    map95 = metrics.box.map * 100

    table = Table(
        title="BÁO CÁO ĐÁNH GIÁ ĐỊNH LƯỢNG (TEST SET)",
        border_style="bright_blue",
    )
    table.add_column("Chỉ Số Đo Lường", style="cyan")
    table.add_column("Kết Quả (%)", style="bold green", justify="right")
    table.add_column("Ý Nghĩa Khoa Học", style="white")

    table.add_row(
        "Precision (Độ chính xác)",
        f"{p:.2f}%",
        "Tỷ lệ dự đoán đúng trên tổng số ca báo vi phạm",
    )
    table.add_row(
        "Recall (Độ bao phủ)",
        f"{r:.2f}%",
        "Khả năng phát hiện đúng, không bỏ sót vi phạm",
    )
    table.add_row(
        "mAP@50",
        f"{map50:.2f}%",
        "Độ chuẩn xác trung bình tại ngưỡng IoU 0.5",
    )
    table.add_row(
        "mAP@50-95",
        f"{map95:.2f}%",
        "Độ chuẩn xác trung bình đa ngưỡng IoU (0.5 đến 0.95)",
    )

    console.print(table)

    metrics_list = [
        {"Chỉ số": "Precision", "Giá trị (%)": p},
        {"Chỉ số": "Recall", "Giá trị (%)": r},
        {"Chỉ số": "mAP@50", "Giá trị (%)": map50},
        {"Chỉ số": "mAP@50-95", "Giá trị (%)": map95},
    ]
    plot_metrics_chart(metrics_list)
    export_latex_table(p, r, map50, map95)


if __name__ == "__main__":
    main()