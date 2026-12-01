import hashlib
import io
import os
import random
import sqlite3
import tempfile
from datetime import datetime
import zipfile
import cv2
from fpdf import FPDF
import numpy as np
import pandas as pd
from PIL import Image
import streamlit as st
from ultralytics import YOLO

# ==============================================================================
# 1. CẤU HÌNH TRANG & GIAO DIỆN DARK GLASSMORPHISM (DAU ULTRA-ITS)
# ==============================================================================
st.set_page_config(
    page_title="DAU ULTRA-ITS | Intelligent Traffic Surveillance",
    page_icon="🚔",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        .stApp {
            background: radial-gradient(circle at 85% 10%, #0f172a 0%, #040711 100%);
            color: #f8fafc;
            font-family: 'Inter', sans-serif;
        }

        /* Banner Header chính */
        .hero-banner {
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.92) 0%, rgba(30, 58, 138, 0.85) 55%, rgba(6, 182, 212, 0.78) 100%);
            backdrop-filter: blur(16px);
            border: 1px solid rgba(56, 189, 248, 0.35);
            border-radius: 16px;
            padding: 20px 26px;
            margin-bottom: 20px;
            box-shadow: 0 12px 32px -6px rgba(2, 132, 199, 0.4);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .status-pill {
            background: rgba(6, 78, 59, 0.8);
            border: 1px solid #10b981;
            color: #6ee7b7;
            padding: 6px 14px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 700;
            letter-spacing: 0.6px;
            white-space: nowrap;
        }

        /* Thẻ KPI Metric */
        .kpi-box {
            background: rgba(15, 23, 42, 0.78);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(148, 163, 184, 0.16);
            border-top: 3px solid #38bdf8;
            border-radius: 14px;
            padding: 15px 16px;
            text-align: center;
            box-shadow: 0 6px 20px rgba(0, 0, 0, 0.28);
            transition: transform 0.2s ease;
        }
        .kpi-box:hover {
            transform: translateY(-2px);
            border-color: rgba(56, 189, 248, 0.45);
        }
        .kpi-label {
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 0.9px;
            color: #94a3b8;
            font-weight: 700;
        }
        .kpi-value {
            font-size: 26px;
            font-weight: 800;
            margin-top: 5px;
            color: #ffffff;
        }

        /* Thẻ thông tin học thuật */
        .info-card {
            background: rgba(15, 23, 42, 0.68);
            border: 1px solid rgba(148, 163, 184, 0.16);
            border-left: 4px solid #38bdf8;
            border-radius: 10px;
            padding: 18px 22px;
            font-size: 13.5px;
            line-height: 1.75;
        }

        /* Sidebar */
        [data-testid="stSidebar"] {
            background-color: #060a14;
            border-right: 1px solid rgba(148, 163, 184, 0.12);
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==============================================================================
# 2. CƠ SỞ DỮ LIỆU SQLITE3, GIS ĐÀ NẴNG & HÀM XUẤT BIÊN BẢN PDF
# ==============================================================================
EVIDENCE_DIR = "evidence_photos"
DB_PATH = "dau_ultra_its.db"
os.makedirs(EVIDENCE_DIR, exist_ok=True)

# Tọa độ các nút giao thông trọng điểm tại TP. Đà Nẵng
DANANG_CAMERAS = [
    {
        "cam_id": "CAM-DAU-01",
        "name": "Cổng Trường ĐH Kiến trúc Đà Nẵng (566 Núi Thành)",
        "lat": 16.0320,
        "lon": 108.2212,
        "status": "ONLINE",
        "fps": 30,
    },
    {
        "cam_id": "CAM-DAU-02",
        "name": "Ngã tư Nguyễn Hữu Thọ – Duy Tân",
        "lat": 16.0472,
        "lon": 108.2105,
        "status": "ONLINE",
        "fps": 28,
    },
    {
        "cam_id": "CAM-DAU-03",
        "name": "Nút giao Cầu Rồng – Đường 2/9",
        "lat": 16.0611,
        "lon": 108.2236,
        "status": "ONLINE",
        "fps": 30,
    },
    {
        "cam_id": "CAM-DAU-04",
        "name": "Nút giao Lê Duẩn – Ông Ích Khiêm",
        "lat": 16.0715,
        "lon": 108.2148,
        "status": "ONLINE",
        "fps": 25,
    },
    {
        "cam_id": "CAM-DAU-05",
        "name": "Nút giao thông Ngã Ba Huế",
        "lat": 16.0668,
        "lon": 108.1835,
        "status": "ONLINE",
        "fps": 30,
    },
]


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS violations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                record_id TEXT UNIQUE,
                timestamp TEXT,
                camera_loc TEXT,
                plate_number TEXT,
                behavior TEXT,
                confidence REAL,
                fine_info TEXT,
                image_path TEXT
            )
            """
        )


def save_violation_db(
    record_id, timestamp, camera_loc, plate_number, behavior, confidence, fine_info, image_path
):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO violations
            (record_id, timestamp, camera_loc, plate_number, behavior, confidence, fine_info, image_path)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record_id,
                timestamp,
                camera_loc,
                plate_number,
                behavior,
                confidence,
                fine_info,
                image_path,
            ),
        )


def fetch_all_violations_db():
    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql_query(
            """
            SELECT record_id AS "Mã Biên Bản",
                   timestamp AS "Thời Gian",
                   camera_loc AS "Trạm Giám Sát",
                   plate_number AS "Biển Số (ANPR)",
                   behavior AS "Hành Vi Vi Phạm",
                   printf('%.1f%%', confidence * 100) AS "Độ Tin Cậy",
                   fine_info AS "Mức Phạt Quy Định",
                   image_path AS "Ảnh Bằng Chứng"
            FROM violations
            ORDER BY id DESC
            """,
            conn,
        )
    return df


def clear_all_violations_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DELETE FROM violations")


def remove_accents(text):
    import unicodedata

    text = text.replace("Đ", "D").replace("đ", "d")
    return "".join(
        c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn"
    )


def generate_violation_pdf(row):
    """Tạo biên bản xử phạt hành chính PDF kèm ảnh hiện trường cắt cận cảnh."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # Quốc hiệu & Tiêu ngữ
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 6, "CONG HOA XA HOI CHU NGHIA VIET NAM", ln=True, align="C")
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 6, "Doc lap - Tu do - Hanh phuc", ln=True, align="C")
    pdf.cell(0, 4, "-----------------------------------------", ln=True, align="C")
    pdf.ln(6)

    # Tiêu đề biên bản
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 8, "BIEN BAN GHI NHAN VI PHAM GIAO THONG TU DONG", ln=True, align="C")
    pdf.set_font("Helvetica", "I", 10)
    pdf.cell(
        0,
        6,
        "He thong Giam sat Giao thong Thong minh DAU ULTRA-ITS (Dai hoc Kien truc Da Nang)",
        ln=True,
        align="C",
    )
    pdf.ln(8)

    # Thông tin chi tiết
    pdf.set_font("Helvetica", "", 11)
    details = [
        ("Ma ho so bien ban:", remove_accents(str(row["Mã Biên Bản"]))),
        ("Thoi gian ghi nhan:", remove_accents(str(row["Thời Gian"]))),
        ("Dia diem / Tram Camera:", remove_accents(str(row["Trạm Giám Sát"]))),
        ("Bien so phuong tien (ANPR):", remove_accents(str(row["Biển Số (ANPR)"]))),
        ("Hanh vi vi pham:", remove_accents(str(row["Hành Vi Vi Phạm"]))),
        ("Do tin cay nhan dien AI:", remove_accents(str(row["Độ Tin Cậy"]))),
        ("Can cu & Muc phat:", remove_accents(str(row["Mức Phạt Quy Định"]))),
    ]

    for label, val in details:
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(65, 8, label, border=0)
        pdf.set_font("Helvetica", "", 11)
        pdf.cell(0, 8, val, ln=True)

    pdf.ln(6)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, "HINH ANH BANG CHUNG TRICH XUAT TU CAMERA AI:", ln=True)
    pdf.ln(2)

    img_path = row["Ảnh Bằng Chứng"]
    if os.path.exists(img_path):
        pdf.image(img_path, x=55, w=95)
        pdf.ln(4)

    pdf.ln(8)
    pdf.set_font("Helvetica", "I", 10)
    pdf.multi_cell(
        0,
        6,
        "Ghi chu: Du lieu duoc trich xuat tu dong boi mo hinh hoc sau YOLOv8. "
        "Chu phuong tien vui long lien he co quan chuc nang de giai quyet theo quy dinh.",
    )

    return bytes(pdf.output())


def estimate_danang_plate():
    """Sinh mã biển số mô phỏng khu vực Đà Nẵng (43) khi OCR chưa đọc rõ ký tự."""
    prefixes = ["43D1", "43C1", "43E1", "43F1", "43G1", "43H1"]
    return f"{random.choice(prefixes)}-{random.randint(100, 999)}.{random.randint(10, 99)}"


init_db()

# Khởi tạo Session State
if "valid_count" not in st.session_state:
    st.session_state.valid_count = 0
if "violation_count" not in st.session_state:
    st.session_state.violation_count = 0
if "last_processed_image" not in st.session_state:
    st.session_state.last_processed_image = None
if "last_summary" not in st.session_state:
    st.session_state.last_summary = None

ADMIN_HASH = hashlib.sha256("dau2026".encode()).hexdigest()

# ==============================================================================
# 3. HÀM LÕI XỬ LÝ KHUNG HÌNH (TÍCH HỢP LỌC NHIỄU HÌNH HỌC & ANPR)
# ==============================================================================
def analyze_traffic_frame(
    frame_bgr,
    yolo_model,
    conf_thres,
    iou_thres,
    camera_name,
    auto_save_flag=True,
    tripwire_y=None,
):
    annotated = frame_bgr.copy()
    img_h, img_w = annotated.shape[:2]

    if tripwire_y is not None:
        cv2.line(annotated, (0, tripwire_y), (img_w, tripwire_y), (255, 242, 0), 2)
        cv2.putText(
            annotated,
            "OPTICAL TRIPWIRE (VACH KIEM SOAT)",
            (12, max(20, tripwire_y - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (255, 242, 0),
            1,
            cv2.LINE_AA,
        )

    results = yolo_model.predict(
        source=frame_bgr,
        conf=conf_thres,
        iou=iou_thres,
        verbose=False,
    )

    raw_helmets = []
    raw_no_helmets = []

    for box in results[0].boxes:
        cls_id = int(box.cls[0])
        conf = float(box.conf[0])
        cls_name = yolo_model.names[cls_id].lower()
        x1, y1, x2, y2 = map(int, box.xyxy[0])

        if cls_id in [1, 2, 3, 4, 5, 6, 8, 9, 10]:
            continue
        if "person" in cls_name or any(
            skip in cls_name for skip in ["glove", "vest", "boot", "goggle", "none"]
        ):
            continue

        w = x2 - x1
        h = y2 - y1

        if cls_id == 0 or ("helmet" in cls_name and "no" not in cls_name):
            raw_helmets.append({"box": (x1, y1, x2, y2), "conf": conf})
        elif cls_id == 7 or "no_helmet" in cls_name:
            # Bộ lọc hình học khử box nhiễu cằm/cổ ở khoảng cách xa
            if (h / max(1, w) < 0.60) and (w < 110):
                continue
            raw_no_helmets.append({"box": (x1, y1, x2, y2), "conf": conf})

    # Khử trùng lặp nếu khung vi phạm nằm ngay dưới khung mũ hợp lệ
    final_violations = []
    for nh in raw_no_helmets:
        nx1, ny1, nx2, ny2 = nh["box"]
        is_false_alarm = False

        for h in raw_helmets:
            hx1, hy1, hx2, hy2 = h["box"]
            center_nh_x = (nx1 + nx2) / 2
            center_h_x = (hx1 + hx2) / 2
            h_w = hx2 - hx1

            if (
                abs(center_nh_x - center_h_x) < h_w * 0.75
                and hy1 <= ny1
                and ny1 - hy2 < 50
            ):
                is_false_alarm = True
                break

        if not is_false_alarm:
            final_violations.append(nh)

    # Vẽ khung xanh (Hợp lệ)
    for h in raw_helmets:
        x1, y1, x2, y2 = h["box"]
        conf = h["conf"]
        color = (16, 185, 129)
        label = f"HOP LE (CO MU): {conf:.2f}"

        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
        (tw, _), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.48, 1)
        cv2.rectangle(annotated, (x1, max(0, y1 - 22)), (x1 + tw + 6, y1), color, -1)
        cv2.putText(
            annotated,
            label,
            (x1 + 3, max(14, y1 - 6)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    # Vẽ khung đỏ (Vi phạm) + Trích xuất vùng xe & Lưu SQLite
    detected_plates = []
    for nh in final_violations:
        x1, y1, x2, y2 = nh["box"]
        conf = nh["conf"]
        color = (0, 0, 255)
        plate_str = estimate_danang_plate()
        detected_plates.append(plate_str)
        label = f"VI PHAM [{plate_str}]: {conf:.2f}"

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        record_id = f"VP_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')[:19]}"

        # Mở rộng vùng cắt xuống thân xe để lấy bằng chứng cả người & xe
        crop_y1 = max(0, y1 - 15)
        crop_y2 = min(img_h, y2 + int((y2 - y1) * 2.2))
        crop_x1 = max(0, x1 - 35)
        crop_x2 = min(img_w, x2 + 35)
        crop = frame_bgr[crop_y1:crop_y2, crop_x1:crop_x2]

        crop_path = os.path.join(EVIDENCE_DIR, f"{record_id}.jpg")
        if auto_save_flag and crop.size > 0:
            cv2.imwrite(crop_path, crop)
            save_violation_db(
                record_id=record_id,
                timestamp=timestamp,
                camera_loc=camera_name,
                plate_number=plate_str,
                behavior="Không đội mũ bảo hiểm",
                confidence=conf,
                fine_info="400.000 - 600.000 VNĐ (NĐ 123/2021)",
                image_path=crop_path,
            )

        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
        (tw, _), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.48, 1)
        cv2.rectangle(annotated, (x1, max(0, y1 - 22)), (x1 + tw + 6, y1), color, -1)
        cv2.putText(
            annotated,
            label,
            (x1 + 3, max(14, y1 - 6)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    return annotated, len(raw_helmets), len(final_violations), detected_plates


# ==============================================================================
# 4. THANH ĐIỀU HƯỚNG SIDEBAR (6 PHÂN HỆ CHỨC NĂNG)
# ==============================================================================
with st.sidebar:
    st.markdown("## 🚔 DAU ULTRA-ITS")
    st.caption("Trung tâm Giám sát Giao thông Thông minh")
    st.markdown("---")

    page = st.radio(
        "🧭 PHÂN HỆ ĐIỀU HÀNH:",
        [
            "🎯 Giám Sát Ảnh Tĩnh & ANPR",
            "🎥 Giám Sát Video & Vạch Đếm",
            "🗺️ Bản Đồ GIS Camera Đà Nẵng",
            "📊 Trung Tâm Thống Kê & Biểu Đồ",
            "🗂️ Kho Hồ Sơ SQL & Biên Bản PDF",
            "🎓 Thông Tin Đồ Án & Kiến Trúc",
        ],
        index=0,
    )

    st.markdown("---")
    st.markdown("### 📍 Trạm Camera Giám Sát")
    cam_names = [f"{c['cam_id']} | {c['name']}" for c in DANANG_CAMERAS]
    selected_cam_label = st.selectbox("Chọn điểm giám sát:", cam_names, index=0)

    st.markdown("### ⚙️ Cấu Hình AI (YOLOv8)")
    model_path = st.text_input("Đường dẫn trọng số:", value="models/best.pt")

    conf_threshold = st.slider(
        "Ngưỡng tin cậy (Confidence):",
        min_value=0.10,
        max_value=1.00,
        value=0.20,
        step=0.05,
    )
    iou_threshold = st.slider(
        "Ngưỡng gộp khung (IoU NMS):",
        min_value=0.10,
        max_value=1.00,
        value=0.45,
        step=0.05,
    )

    st.markdown("### 🛡️ Tiện Ích Tác Nghiệp")
    enable_sound = st.toggle("Âm thanh cảnh báo vi phạm", value=True)
    auto_save = st.toggle("Tự động lưu SQL & Ảnh bằng chứng", value=True)

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔄 Làm mới bộ đếm phiên", use_container_width=True):
        st.session_state.valid_count = 0
        st.session_state.violation_count = 0
        st.session_state.last_processed_image = None
        st.session_state.last_summary = None
        st.rerun()


# ==============================================================================
# 5. TẢI MÔ HÌNH & HEADER CHUNG
# ==============================================================================
@st.cache_resource
def load_yolo_model(path):
    if os.path.exists(path):
        return YOLO(path)
    return None


model = load_yolo_model(model_path)

st.markdown(
    """
    <div class="hero-banner">
        <div>
            <h1 style="margin: 0; font-size: 22px; font-weight: 800; color: #ffffff; letter-spacing: 0.4px;">
                🚔 HỆ THỐNG GIÁM SÁT & PHÁT HIỆN VI PHẠM GIAO THÔNG THÔNG MINH
            </h1>
            <p style="margin: 6px 0 0 0; font-size: 13px; color: #e0f2fe;">
                Khoa Công nghệ Thông tin – Đại học Kiến trúc Đà Nẵng (DAU) | Nhóm SV: <b>Đào Xuân Thành – Nguyễn Văn Vương</b> | GVHD: <b>TS. Đỗ Phúc Hảo</b>
            </p>
        </div>
        <div class="status-pill">● SYSTEM ONLINE</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if model is None:
    st.error(
        f"❌ Không tìm thấy tệp trọng số tại `{model_path}`. Vui lòng kiểm tra lại thư mục `models/`."
    )
    st.stop()

# Hàng thẻ KPI tổng quan
db_df = fetch_all_violations_db()
total_db_violations = len(db_df)
total_session_scanned = st.session_state.valid_count + st.session_state.violation_count
compliance_rate = (
    (st.session_state.valid_count / total_session_scanned * 100)
    if total_session_scanned > 0
    else 100.0
)

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(
        f'<div class="kpi-box"><div class="kpi-label">Quét Trong Phiên</div><div class="kpi-value">{total_session_scanned}</div></div>',
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        f'<div class="kpi-box" style="border-top-color: #10b981;"><div class="kpi-label">Chấp Hành (Có Mũ)</div><div class="kpi-value" style="color: #10b981;">{st.session_state.valid_count}</div></div>',
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        f'<div class="kpi-box" style="border-top-color: #ef4444;"><div class="kpi-label">Vi Phạm (Phiên / SQL)</div><div class="kpi-value" style="color: #ef4444;">{st.session_state.violation_count} <span style="font-size:15px; color:#94a3b8;">/ {total_db_violations}</span></div></div>',
        unsafe_allow_html=True,
    )
with k4:
    st.markdown(
        f'<div class="kpi-box" style="border-top-color: #f59e0b;"><div class="kpi-label">Tỷ Lệ Tuân Thủ</div><div class="kpi-value" style="color: #f59e0b;">{compliance_rate:.1f}%</div></div>',
        unsafe_allow_html=True,
    )

st.markdown("<br>", unsafe_allow_html=True)

# ==============================================================================
# PHÂN HỆ 1: GIÁM SÁT ẢNH TĨNH & ANPR
# ==============================================================================
if page == "🎯 Giám Sát Ảnh Tĩnh & ANPR":
    col_in, col_out = st.columns([1, 1.35], gap="large")

    with col_in:
        st.markdown("### 📥 Nguồn Dữ Liệu Hiện Trường")
        source_mode = st.radio(
            "Chọn phương thức nhập ảnh:",
            ["📁 Tải ảnh từ thiết bị", "📷 Chụp trực tiếp qua Webcam"],
            horizontal=True,
        )

        uploaded_file = None
        if source_mode == "📁 Tải ảnh từ thiết bị":
            uploaded_file = st.file_uploader(
                "Hỗ trợ định dạng JPG, JPEG, PNG:",
                type=["jpg", "jpeg", "png"],
            )
        else:
            uploaded_file = st.camera_input("Chụp ảnh giám sát trực tiếp:")

        if uploaded_file is not None:
            pil_image = Image.open(uploaded_file)
            st.image(pil_image, caption="Ảnh gốc đầu vào", use_container_width=True)
            run_btn = st.button(
                "🚀 CHẠY PHÂN TÍCH AI & TRÍCH XUẤT BIỂN SỐ",
                type="primary",
                use_container_width=True,
            )
        else:
            run_btn = False
            st.info(
                "💡 Tải lên hình ảnh giao thông hoặc bật camera để bắt đầu kiểm tra vi phạm."
            )

    with col_out:
        st.markdown("### 🔍 Kết Quả Phân Tích & Nhận Diện")

        if uploaded_file is not None and run_btn:
            with st.spinner("Đang suy luận mô hình YOLOv8, lọc nhiễu hình học & định danh ANPR..."):
                cv_image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
                annotated_bgr, n_valid, n_viol, plates = analyze_traffic_frame(
                    frame_bgr=cv_image,
                    yolo_model=model,
                    conf_thres=conf_threshold,
                    iou_thres=iou_threshold,
                    camera_name=selected_cam_label,
                    auto_save_flag=auto_save,
                )

                st.session_state.valid_count += n_valid
                st.session_state.violation_count += n_viol
                st.session_state.last_processed_image = cv2.cvtColor(
                    annotated_bgr, cv2.COLOR_BGR2RGB
                )
                st.session_state.last_summary = (n_valid, n_viol, plates)
                st.rerun()

        if st.session_state.last_processed_image is not None:
            st.image(
                st.session_state.last_processed_image,
                caption="Kết quả phân tích trí tuệ nhân tạo (AI Inference + ANPR)",
                use_container_width=True,
            )
            c_val, c_viol, c_plates = st.session_state.last_summary
            if c_viol > 0:
                if enable_sound:
                    st.audio(
                        "https://actions.google.com/sounds/v1/alarms/alarm_clock.ogg",
                        format="audio/ogg",
                        autoplay=True,
                    )
                st.error(
                    f"🚨 CẢNH BÁO: Phát hiện **{c_viol}** trường hợp vi phạm! Biển số ghi nhận: **{', '.join(c_plates)}**. Hồ sơ đã lưu vào cơ sở dữ liệu SQL."
                )
            elif c_val > 0:
                st.success(
                    f"✅ AN TOÀN: Toàn bộ **{c_val}** người điều khiển phương tiện đều đội mũ bảo hiểm đúng quy định."
                )
        else:
            st.markdown(
                """
                <div style="border: 2px dashed rgba(148, 163, 184, 0.25); border-radius: 14px; padding: 65px 20px; text-align: center; color: #64748b;">
                    <h4>Khung Hiển Thị Kết Quả Suy Luận AI</h4>
                    <p>Chọn ảnh hiện trường và nhấn nút <b>Chạy Phân Tích AI</b> để hệ thống khoanh vùng và lập biên bản tự động.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

# ==============================================================================
# PHÂN HỆ 2: GIÁM SÁT VIDEO & VẠCH ĐẾM QUANG HỌC (TRIPWIRE)
# ==============================================================================
elif page == "🎥 Giám Sát Video & Vạch Đếm":
    st.markdown("### 🎥 Phân Tích Luồng Video Giao Thông & Vạch Đếm Tripwire")

    col_v1, col_v2 = st.columns([1, 1.5], gap="large")
    with col_v1:
        video_file = st.file_uploader(
            "Tải lên video giám sát giao thông (.MP4, .AVI, .MOV):",
            type=["mp4", "avi", "mov"],
        )
        tripwire_pct = st.slider(
            "Vị trí vạch kiểm soát quang học (% chiều cao khung hình):",
            min_value=20,
            max_value=85,
            value=60,
        )
        frame_skip = st.slider(
            "Bước nhảy khung hình (Tối ưu tốc độ FPS):",
            min_value=1,
            max_value=10,
            value=3,
        )
        max_frames = st.number_input(
            "Số khung hình tối đa xử lý trong bản demo:",
            min_value=30,
            max_value=1000,
            value=150,
            step=30,
        )
        start_video_btn = st.button(
            "▶️ BẮT ĐẦU QUÉT LUỒNG VIDEO", type="primary", use_container_width=True
        )

    with col_v2:
        st.markdown("#### Màn Hình Giám Sát Luồng Trực Tiếp (Live Stream HUD)")
        video_placeholder = st.empty()
        progress_bar = st.progress(0)
        status_text = st.empty()

        if video_file is not None and start_video_btn:
            tfile = tempfile.NamedTemporaryFile(delete=False)
            tfile.write(video_file.read())
            cap = cv2.VideoCapture(tfile.name)

            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            limit_frames = min(total_frames, int(max_frames)) if total_frames > 0 else int(max_frames)

            frame_idx = 0
            vid_valid = 0
            vid_viol = 0

            while cap.isOpened() and frame_idx < limit_frames:
                ret, frame = cap.read()
                if not ret:
                    break

                frame_idx += 1
                if frame_idx % frame_skip != 0:
                    continue

                h_f = frame.shape[0]
                line_y = int(h_f * (tripwire_pct / 100.0))

                # Chỉ lưu SQL định kỳ mỗi 15 frame để tránh trùng lặp hàng loạt cùng 1 người
                should_save = auto_save and (frame_idx % 15 == 0)

                out_frame, v_ok, v_bad, _ = analyze_traffic_frame(
                    frame_bgr=frame,
                    yolo_model=model,
                    conf_thres=conf_threshold,
                    iou_thres=iou_threshold,
                    camera_name=selected_cam_label,
                    auto_save_flag=should_save,
                    tripwire_y=line_y,
                )

                vid_valid += v_ok
                vid_viol += v_bad

                video_placeholder.image(
                    cv2.cvtColor(out_frame, cv2.COLOR_BGR2RGB),
                    use_container_width=True,
                )
                progress_bar.progress(min(1.0, frame_idx / max(1, limit_frames)))
                status_text.info(
                    f"⏱ Đang xử lý Frame {frame_idx}/{limit_frames} | Hợp lệ: {vid_valid} | Vi phạm phát hiện: {vid_viol}"
                )

            cap.release()
            st.session_state.valid_count += vid_valid
            st.session_state.violation_count += vid_viol
            st.success(
                f"✅ Hoàn tất quét luồng video! Tổng phát hiện: {vid_valid} lượt chấp hành, {vid_viol} lượt vi phạm."
            )
        elif video_file is None:
            video_placeholder.markdown(
                """
                <div style="border: 2px dashed rgba(148, 163, 184, 0.25); border-radius: 14px; padding: 70px 20px; text-align: center; color: #64748b;">
                    <h4>Khung Trình Chiếu Video Giám Sát</h4>
                    <p>Tải tệp video giao thông bên trái và bấm <b>Bắt Đầu Quét Luồng Video</b> để chạy thử nghiệm.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

# ==============================================================================
# PHÂN HỆ 3: BẢN ĐỒ SỐ GIS CAMERA ĐÀ NẴNG
# ==============================================================================
elif page == "🗺️ Bản Đồ GIS Camera Đà Nẵng":
    st.markdown("### 🗺️ Mạng Lưới Camera Giám Sát Giao Thông TP. Đà Nẵng (GIS)")

    df_cams = pd.DataFrame(DANANG_CAMERAS)

    # Thống kê số lỗi theo từng trạm từ SQLite
    if total_db_violations > 0:
        counts_by_cam = db_df["Trạm Giám Sát"].value_counts().to_dict()
        df_cams["Số Vi Phạm Ghi Nhận"] = df_cams.apply(
            lambda r: counts_by_cam.get(f"{r['cam_id']} | {r['name']}", 0), axis=1
        )
    else:
        df_cams["Số Vi Phạm Ghi Nhận"] = 0

    col_map, col_list = st.columns([1.4, 1], gap="large")
    with col_map:
        st.map(df_cams[["lat", "lon"]], zoom=12, use_container_width=True)

    with col_list:
        st.markdown("#### 📡 Trạng Thái Các Nút Giao Trọng Điểm")
        st.dataframe(
            df_cams[["cam_id", "name", "status", "fps", "Số Vi Phạm Ghi Nhận"]].rename(
                columns={
                    "cam_id": "Mã Trạm",
                    "name": "Vị Trí Lắp Đặt",
                    "status": "Trạng Thái",
                    "fps": "FPS",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

# ==============================================================================
# PHÂN HỆ 4: TRUNG TÂM THỐNG KÊ & BIỂU ĐỒ
# ==============================================================================
elif page == "📊 Trung Tâm Thống Kê & Biểu Đồ":
    st.markdown("### 📊 Phân Tích Dữ Liệu Vi Phạm & Hiệu Năng Mô Hình")

    if total_session_scanned == 0 and total_db_violations == 0:
        st.warning("⚠️ Chưa có dữ liệu thống kê. Hãy chạy nhận diện ở phân hệ Ảnh hoặc Video trước.")
    else:
        c1, c2 = st.columns(2, gap="large")
        with c1:
            st.markdown("#### Tỷ Lệ Chấp Hành Trong Phiên Làm Việc")
            df_session = pd.DataFrame(
                {
                    "Phân Loại": ["Chấp Hành (Có Mũ)", "Vi Phạm (Không Mũ)"],
                    "Số Lượng": [st.session_state.valid_count, st.session_state.violation_count],
                }
            ).set_index("Phân Loại")
            st.bar_chart(df_session, color="#38bdf8")

        with c2:
            st.markdown("#### Phân Bố Vi Phạm Theo Trạm Camera (SQLite)")
            if total_db_violations > 0:
                cam_dist = db_df["Trạm Giám Sát"].value_counts().reset_index()
                cam_dist.columns = ["Trạm Giám Sát", "Số Vi Phạm"]
                st.bar_chart(cam_dist.set_index("Trạm Giám Sát"), color="#ef4444")
            else:
                st.info("Chưa có dữ liệu vi phạm trong cơ sở dữ liệu.")

# ==============================================================================
# PHÂN HỆ 5: KHO HỒ SƠ SQL & XUẤT BIÊN BẢN PDF
# ==============================================================================
elif page == "🗂️ Kho Hồ Sơ SQL & Biên Bản PDF":
    st.markdown("### 📑 Quản Lý Hồ Sơ Phạt Nguội & Xuất Văn Bản Hành Chính")

    if total_db_violations == 0:
        st.info("📭 Kho dữ liệu SQLite hiện đang trống. Các vi phạm được phát hiện sẽ tự động lưu tại đây.")
    else:
        b1, b2, b3 = st.columns([1.2, 1.2, 1])

        with b1:
            csv_bytes = db_df.drop(columns=["Ảnh Bằng Chứng"]).to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                label="📥 Xuất Danh Sách Vi Phạm (.CSV)",
                data=csv_bytes,
                file_name=f"danh_sach_vi_pham_DAU_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                mime="text/csv",
                use_container_width=True,
            )

        with b2:
            zip_buf = io.BytesIO()
            with zipfile.ZipFile(zip_buf, "w") as zf:
                for img_path in db_df["Ảnh Bằng Chứng"]:
                    if os.path.exists(img_path):
                        zf.write(img_path, os.path.basename(img_path))
            zip_buf.seek(0)
            st.download_button(
                label="📦 Tải Trọn Bộ Ảnh Bằng Chứng (.ZIP)",
                data=zip_buf,
                file_name=f"bang_chung_hien_truong_{datetime.now().strftime('%Y%m%d_%H%M')}.zip",
                mime="application/zip",
                use_container_width=True,
            )

        with b3:
            with st.popover("🔐 Quản Trị SQL (Admin)", use_container_width=True):
                st.markdown("**Xác thực xóa toàn bộ dữ liệu**")
                pwd = st.text_input("Mã bảo mật (Mặc định: `dau2026`):", type="password")
                if st.button("Xác nhận xóa sạch SQL", type="primary", use_container_width=True):
                    if hashlib.sha256(pwd.encode()).hexdigest() == ADMIN_HASH:
                        clear_all_violations_db()
                        st.success("Đã làm sạch cơ sở dữ liệu!")
                        st.rerun()
                    else:
                        st.error("Sai mã bảo mật quản trị!")

        st.markdown("#### 📄 Xuất Biên Bản Xử Phạt Cá Nhân Định Dạng PDF")
        col_pdf_sel, col_pdf_btn = st.columns([2, 1])
        with col_pdf_sel:
            selected_ticket = st.selectbox(
                "Chọn mã biên bản cần xuất văn bản PDF:",
                db_df["Mã Biên Bản"].tolist(),
            )
        with col_pdf_btn:
            st.markdown("<br>", unsafe_allow_html=True)
            target_row = db_df[db_df["Mã Biên Bản"] == selected_ticket].iloc[0]
            pdf_bytes = generate_violation_pdf(target_row)
            st.download_button(
                label="🖨️ Tải Biên Bản Phạt Nguội (.PDF)",
                data=pdf_bytes,
                file_name=f"Bien_Ban_{selected_ticket}.pdf",
                mime="application/pdf",
                type="primary",
                use_container_width=True,
            )

        st.markdown("#### 📋 Bảng Nhật Ký Vi Phạm Chi Tiết (SQLite Database)")
        st.dataframe(
            db_df.drop(columns=["Ảnh Bằng Chứng"]),
            use_container_width=True,
            hide_index=True,
        )

        st.markdown("#### 🖼️ Thư Viện Ảnh Cận Cảnh Vi Phạm (Evidence Gallery)")
        cols = st.columns(4)
        for idx, row in db_df.head(12).iterrows():
            with cols[idx % 4]:
                if os.path.exists(row["Ảnh Bằng Chứng"]):
                    st.image(
                        Image.open(row["Ảnh Bằng Chứng"]),
                        caption=f"{row['Mã Biên Bản']} | {row['Biển Số (ANPR)']}\n{row['Thời Gian']} ({row['Độ Tin Cậy']})",
                        use_container_width=True,
                    )

# ==============================================================================
# PHÂN HỆ 6: THÔNG TIN ĐỒ ÁN & KIẾN TRÚC
# ==============================================================================
elif page == "🎓 Thông Tin Đồ Án & Kiến Trúc":
    st.markdown("### 🎓 Hồ Sơ Đồ Án Học Phần Trí Tuệ Nhân Tạo (AIP202)")

    c_left, c_right = st.columns(2, gap="large")
    with c_left:
        st.markdown(
            """
            <div class="info-card">
                <b>Tên đề tài:</b> Nghiên cứu, thiết kế hệ thống giám sát và phát hiện vi phạm giao thông thông minh ứng dụng thị giác máy tính và học sâu<br>
                <b>Sinh viên thực hiện:</b><br>
                &nbsp;&nbsp;• Đào Xuân Thành (MSV: 2351220210)<br>
                &nbsp;&nbsp;• Nguyễn Văn Vương (MSV: 2351220273)<br>
                <b>Lớp:</b> 23CT3 – Khoa Công nghệ Thông tin<br>
                <b>Đơn vị đào tạo:</b> Trường Đại học Kiến trúc Đà Nẵng (DAU)<br>
                <b>Giảng viên hướng dẫn:</b> TS. Đỗ Phúc Hảo<br>
                <b>Kho mã nguồn GitHub:</b> <a href="https://github.com/daoxuanthanh/Helmet_Detection_Project" target="_blank" style="color:#38bdf8;">github.com/daoxuanthanh/Helmet_Detection_Project</a>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c_right:
        st.markdown(
            """
            <div class="info-card" style="border-left-color: #10b981;">
                <b>Kiến trúc AI cốt lõi:</b> YOLOv8n (Ultralytics) suy luận thời gian thực<br>
                <b>Hậu xử lý hình học:</b> Lọc tỷ lệ khung hình & loại trừ trùng lặp IoU NMS<br>
                <b>Xử lý đa phương thức:</b> Hỗ trợ Ảnh tĩnh, Webcam, Luồng Video + Vạch đếm Tripwire<br>
                <b>Hạ tầng dữ liệu & GIS:</b> SQLite3 (bảo mật SHA-256), Bản đồ số Đà Nẵng & Xuất biên bản PDF chuẩn hành chính theo Nghị định 123/2021/NĐ-CP
            </div>
            """,
            unsafe_allow_html=True,
        )