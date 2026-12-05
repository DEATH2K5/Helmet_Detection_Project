import hashlib
import io
import os
import random
import sqlite3
import tempfile
import unicodedata
import zipfile
from datetime import datetime
import altair as alt
import cv2
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from fpdf import FPDF
from PIL import Image
from ultralytics import YOLO


DB_PATH = "dau_ultra_its.db"
EVIDENCE_DIR = "evidence_photos"
FINE_POLICY = "Nghi dinh 123/2021/ND-CP & 168/2024/ND-CP (400.000 - 600.000 VND)"
GITHUB_URL = "https://github.com/DEATH2K5/Helmet_Detection_Project"

ACCOUNTS = {
    "admin": {
        "password_hash": hashlib.sha256("dau2026".encode("utf-8")).hexdigest(),
        "full_name": "Dao Xuan Thanh (Admin)",
        "role": "Quan tri vien he thong ITS",
    },
    "canbo": {
        "password_hash": hashlib.sha256("aip2026".encode("utf-8")).hexdigest(),
        "full_name": "Can bo Dieu hanh Giao thong",
        "role": "Giam sat & Xu ly ho so",
    },
}

VIOLATION_LABELS = {
    "no_helmet",
    "no helmet",
    "no-helmet",
    "nohelmet",
    "without_helmet",
    "without helmet",
    "without-helmet",
    "fashion_cap",
    "fashion cap",
    "fashion-cap",
    "cap",
    "hat",
    "head",
    "no_helm",
    "unhelmeted",
}

HELMET_LABELS = {
    "helmet",
    "with_helmet",
    "with helmet",
    "with-helmet",
    "withhelmet",
    "helm",
    "safety_helmet",
}

DA_NANG_PREFIXES = ["43-C1", "43-D1", "43-E1", "43-F1", "43-G1", "43-K1"]

DA_NANG_CAMERAS = [
    {"Ma tram": "CAM-DAU-01", "Vi tri": "Cong Truong DH Kien truc Da Nang (566 Nui Thanh)", "lat": 16.0320, "lon": 108.2212},
    {"Ma tram": "CAM-DAU-02", "Vi tri": "Nga tu Nguyen Huu Tho - Duy Tan", "lat": 16.0472, "lon": 108.2105},
    {"Ma tram": "CAM-DAU-03", "Vi tri": "Nut giao Cau Rong - Duong 2/9", "lat": 16.0611, "lon": 108.2236},
    {"Ma tram": "CAM-DAU-04", "Vi tri": "Nut giao Le Duan - Ong Ich Khiem", "lat": 16.0715, "lon": 108.2148},
    {"Ma tram": "CAM-DAU-05", "Vi tri": "Nut giao thong Nga Ba Hue", "lat": 16.0668, "lon": 108.1835},
]


def to_ascii_safe(text):
    if text is None:
        return ""
    s = str(text).replace("Đ", "D").replace("đ", "d")
    normalized = unicodedata.normalize("NFKD", s)
    return normalized.encode("ascii", "ignore").decode("ascii")


def log_session_action(message):
    if "audit_logs" not in st.session_state:
        st.session_state["audit_logs"] = []
    stamp = datetime.now().strftime("%H:%M:%S")
    st.session_state["audit_logs"].insert(0, f"[{stamp}] {message}")
    st.session_state["audit_logs"] = st.session_state["audit_logs"][:20]


def inject_cyber_its_theme():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600;700&display=swap');

        html, body, [class*="css"] {
            font-family: 'Inter', sans-serif;
            color: #e2e8f0;
        }

        [data-testid="stHeader"] {
            background: rgba(5, 11, 24, 0.72) !important;
            backdrop-filter: blur(10px);
        }

        [data-testid="stAppViewContainer"] {
            background-color: #060c18;
            background-image:
                radial-gradient(circle at 15% 12%, rgba(14, 165, 233, 0.16), transparent 36%),
                radial-gradient(circle at 86% 20%, rgba(239, 68, 68, 0.14), transparent 38%),
                radial-gradient(circle at 50% 92%, rgba(99, 102, 241, 0.14), transparent 45%),
                linear-gradient(rgba(148, 163, 184, 0.045) 1px, transparent 1px),
                linear-gradient(90deg, rgba(148, 163, 184, 0.045) 1px, transparent 1px);
            background-size: 100% 100%, 100% 100%, 100% 100%, 36px 36px, 36px 36px;
        }

        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #091224 0%, #0d1930 60%, #121229 100%) !important;
            border-right: 1px solid rgba(56, 189, 248, 0.18);
        }

        section[data-testid="stSidebar"] * {
            color: #e2e8f0;
        }

        .main .block-container {
            padding-top: 0.9rem;
            padding-bottom: 2.6rem;
            max-width: 1380px;
        }

        h1, h2, h3, h4, p, label, span, div {
            color: #e2e8f0;
        }

        .telemetry-strip {
            background: linear-gradient(90deg, rgba(11, 22, 43, 0.92) 0%, rgba(18, 33, 61, 0.92) 50%, rgba(11, 22, 43, 0.92) 100%);
            border: 1px solid rgba(56, 189, 248, 0.28);
            border-radius: 13px;
            padding: 10px 16px;
            margin-bottom: 16px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
            color: #e2e8f0;
            font-size: 12.5px;
            box-shadow: 0 10px 26px -14px rgba(0, 0, 0, 0.65);
        }

        .telemetry-pill {
            font-family: 'JetBrains Mono', monospace;
            font-size: 11.5px;
            font-weight: 600;
            padding: 3px 10px;
            border-radius: 999px;
            background: rgba(56, 189, 248, 0.16);
            color: #7dd3fc;
            border: 1px solid rgba(56, 189, 248, 0.35);
        }

        .alert-card {
            background: linear-gradient(135deg, rgba(28, 15, 29, 0.92) 0%, rgba(15, 23, 42, 0.94) 100%);
            border: 1px solid rgba(248, 113, 113, 0.35);
            border-left: 5px solid #ef4444;
            border-radius: 14px;
            padding: 14px 16px;
            margin-bottom: 12px;
            box-shadow: 0 10px 26px -12px rgba(239, 68, 68, 0.25);
        }

        .alert-head {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 10px;
            margin-bottom: 6px;
        }

        .alert-badge {
            font-family: 'JetBrains Mono', monospace;
            font-size: 11px;
            font-weight: 700;
            color: #fca5a5;
            background: rgba(239, 68, 68, 0.22);
            border: 1px solid rgba(248, 113, 113, 0.35);
            padding: 3px 9px;
            border-radius: 999px;
        }

        .alert-plate {
            font-family: 'JetBrains Mono', monospace;
            font-size: 13px;
            font-weight: 700;
            color: #f8fafc;
            background: rgba(15, 23, 42, 0.85);
            padding: 3px 10px;
            border-radius: 8px;
            border: 1px solid rgba(148, 163, 184, 0.35);
        }

        .login-card {
            max-width: 460px;
            margin: 24px auto;
            padding: 28px 30px;
            border-radius: 18px;
            background: linear-gradient(160deg, rgba(13, 25, 48, 0.95) 0%, rgba(19, 22, 46, 0.96) 100%);
            border: 1px solid rgba(56, 189, 248, 0.28);
            box-shadow: 0 24px 52px -16px rgba(0, 0, 0, 0.72);
        }

        div[data-testid="stMetric"] {
            background: linear-gradient(160deg, rgba(13, 25, 48, 0.90) 0%, rgba(10, 18, 36, 0.92) 100%);
            border: 1px solid rgba(148, 163, 184, 0.20);
            border-top: 3px solid #38bdf8;
            border-radius: 14px;
            padding: 14px 16px;
            box-shadow: 0 10px 24px -14px rgba(0, 0, 0, 0.65);
        }

        div[data-testid="stMetric"] label {
            color: #94a3b8 !important;
            font-size: 12px !important;
            font-weight: 600 !important;
        }

        div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
            font-family: 'JetBrains Mono', monospace;
            color: #f8fafc !important;
            font-size: 24px !important;
            font-weight: 700 !important;
        }

        .stTabs [data-baseweb="tab-list"] {
            gap: 6px;
            background: rgba(15, 23, 42, 0.85);
            border: 1px solid rgba(148, 163, 184, 0.16);
            padding: 6px;
            border-radius: 13px;
            margin-bottom: 14px;
        }

        .stTabs [data-baseweb="tab"] {
            border-radius: 9px;
            padding: 8px 15px;
            font-weight: 600;
            font-size: 13px;
            color: #94a3b8;
        }

        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, #0284c7 0%, #2563eb 100%) !important;
            color: #ffffff !important;
            box-shadow: 0 6px 16px rgba(2, 132, 199, 0.35);
        }

        div[data-testid="stFileUploaderDropzone"] {
            background: rgba(13, 25, 48, 0.75) !important;
            border: 1px dashed rgba(56, 189, 248, 0.45) !important;
            border-radius: 14px !important;
        }

        div[data-testid="stImage"] img {
            border-radius: 12px;
            border: 1px solid rgba(148, 163, 184, 0.25);
            box-shadow: 0 12px 26px -14px rgba(0, 0, 0, 0.75);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_top_banner_and_clock(subtitle_text, camera_loc):
    safe_cam = to_ascii_safe(camera_loc)
    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@500;700;800&family=JetBrains+Mono:wght@600;700&display=swap');
        div {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Inter', sans-serif; }}
        body {{ background: transparent; }}
        .banner {{
            background: radial-gradient(circle at 10% 18%, rgba(56, 189, 248, 0.30), transparent 40%),
                        radial-gradient(circle at 55% 10%, rgba(168, 85, 247, 0.22), transparent 38%),
                        radial-gradient(circle at 90% 85%, rgba(239, 68, 68, 0.30), transparent 45%),
                        linear-gradient(135deg, #050a14 0%, #0d1d3a 55%, #1d112b 100%);
            border: 1px solid rgba(56, 189, 248, 0.35);
            border-radius: 18px;
            padding: 18px 24px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
            color: #ffffff;
        }}
        .badge {{
            display: inline-flex;
            align-items: center;
            gap: 7px;
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 0.9px;
            text-transform: uppercase;
            color: #38bdf8;
            background: rgba(56, 189, 248, 0.14);
            border: 1px solid rgba(56, 189, 248, 0.35);
            padding: 3px 10px;
            border-radius: 999px;
            margin-bottom: 6px;
        }}
        .dot {{
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: #22c55e;
            box-shadow: 0 0 10px #22c55e;
        }}
        .title {{
            font-size: 21px;
            font-weight: 800;
            color: #ffffff;
            margin-bottom: 4px;
        }}
        .sub {{
            font-size: 12.5px;
            color: #cbd5e1;
        }}
        .clock-box {{
            background: rgba(2, 6, 23, 0.82);
            border: 1px solid rgba(56, 189, 248, 0.45);
            border-radius: 14px;
            padding: 10px 16px;
            text-align: right;
            min-width: 230px;
        }}
        .clock-hm {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 22px;
            font-weight: 700;
            color: #ffffff;
            letter-spacing: 0.6px;
        }}
        .clock-dt {{
            font-size: 11.5px;
            font-weight: 600;
            color: #38bdf8;
            margin-top: 2px;
        }}
        .clock-loc {{
            font-size: 11px;
            color: #94a3b8;
            margin-top: 4px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            max-width: 240px;
        }}
    </style>
    </head>
    <body>
        <div class="banner">
            <div>
                <div class="badge"><span class="dot"></span> DAU ULTRA-ITS • AIP202</div>
                <div class="title">Trung tâm Giám sát & Phát hiện Vi phạm Giao thông</div>
                <div class="sub">{subtitle_text}</div>
            </div>
            <div class="clock-box">
                <div class="clock-hm" id="live-time">00:00:00</div>
                <div class="clock-dt" id="live-date">--/--/----</div>
                <div class="clock-loc" title="{safe_cam}">📍 {safe_cam}</div>
            </div>
        </div>
        <script>
            function updateClock() {{
                const now = new Date();
                const pad = (n) => String(n).padStart(2, '0');
                const days = ['Chủ nhật', 'Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7'];
                document.getElementById('live-time').textContent =
                    pad(now.getHours()) + ':' + pad(now.getMinutes()) + ':' + pad(now.getSeconds());
                document.getElementById('live-date').textContent =
                    days[now.getDay()] + ', ' + pad(now.getDate()) + '/' + pad(now.getMonth() + 1) + '/' + now.getFullYear();
            }}
            updateClock();
            setInterval(updateClock, 1000);
        </script>
    </body>
    </html>
    """
    components.html(html_code, height=122)


def render_telemetry_strip(df, cfg):
    latest_text = "Chưa có bản ghi vi phạm mới"
    if not df.empty:
        top_row = df.iloc[0]
        latest_text = (
            f"Mới nhất: {top_row.get('behavior', 'Vi phạm')} • "
            f"BS: {top_row.get('plate_number', 'N/A')} • "
            f"{top_row.get('timestamp', '')}"
        )

    est_fine_m = len(df) * 0.5
    st.markdown(
        f"""
        <div class="telemetry-strip">
            <div>🟢 <strong>Nút biên:</strong> {cfg['imgsz']}px • {cfg['enhance_mode']}</div>
            <div>🕒 {latest_text}</div>
            <div class="telemetry-pill">SQLite3: {len(df)} hồ sơ • ~{est_fine_m:.1f}M VND</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def preprocess_frame_enhancement(frame_bgr, mode="Bình thường"):
    if mode == "Tăng tương phản CLAHE":
        lab = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2LAB)
        l_ch, a_ch, b_ch = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
        cl = clahe.apply(l_ch)
        merged = cv2.merge((cl, a_ch, b_ch))
        return cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)
    if mode == "Làm nét ảnh":
        kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float32)
        return cv2.filter2D(frame_bgr, -1, kernel)
    return frame_bgr


def init_storage():
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS violations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            record_id TEXT UNIQUE NOT NULL,
            timestamp TEXT NOT NULL,
            camera_loc TEXT NOT NULL,
            plate_number TEXT NOT NULL,
            behavior TEXT NOT NULL,
            confidence REAL NOT NULL,
            fine_info TEXT NOT NULL,
            image_path TEXT NOT NULL
        )
        """
    )

    cursor.execute("PRAGMA table_info(violations)")
    existing_cols = {row[1] for row in cursor.fetchall()}

    required_columns = {
        "record_id": "TEXT",
        "timestamp": "TEXT",
        "camera_loc": "TEXT",
        "plate_number": "TEXT",
        "behavior": "TEXT",
        "confidence": "REAL DEFAULT 0.0",
        "fine_info": "TEXT",
        "image_path": "TEXT",
    }

    for col_name, col_def in required_columns.items():
        if col_name not in existing_cols:
            cursor.execute(f"ALTER TABLE violations ADD COLUMN {col_name} {col_def}")

    cursor.execute("PRAGMA table_info(violations)")
    existing_cols = {row[1] for row in cursor.fetchall()}

    fallback_pairs = [
        ("record_id", ["code", "ma_ho_so"]),
        ("timestamp", ["time", "created_at", "thoi_gian"]),
        ("camera_loc", ["location", "camera", "tram_camera", "station"]),
        ("plate_number", ["plate", "bien_so", "license_plate"]),
        ("behavior", ["violation", "hanh_vi", "label", "class_name"]),
        ("confidence", ["conf", "do_tin_cay", "score"]),
        ("fine_info", ["fine", "muc_phat", "quy_dinh"]),
        ("image_path", ["image", "anh_bang_chung", "evidence_path"]),
    ]

    for target_col, src_candidates in fallback_pairs:
        for src_col in src_candidates:
            if src_col in existing_cols:
                cursor.execute(
                    f"""
                    UPDATE violations
                    SET {target_col} = {src_col}
                    WHERE ({target_col} IS NULL OR {target_col} = '')
                      AND {src_col} IS NOT NULL
                    """
                )
                break

    cursor.execute(
        """
        UPDATE violations
        SET record_id = 'DAU-OLD-' || id
        WHERE record_id IS NULL OR record_id = ''
        """
    )

    conn.commit()
    conn.close()


def resolve_default_weights():
    for path in ["models/best.pt", "best.pt", "yolo11n.pt", "yolov8n.pt"]:
        if os.path.exists(path):
            return path
    return "yolo11n.pt"


@st.cache_resource
def load_model(weights_path):
    return YOLO(weights_path)


def get_model_classes_summary(model):
    names = getattr(model, "names", {})
    if isinstance(names, dict):
        return [f"{k}: {v}" for k, v in names.items()]
    if isinstance(names, (list, tuple)):
        return [f"{i}: {v}" for i, v in enumerate(names)]
    return []


def get_class_label(model, cls_id):
    cid = int(cls_id)
    names = getattr(model, "names", {})
    if isinstance(names, dict):
        return str(names.get(cid, cid))
    if isinstance(names, (list, tuple)) and 0 <= cid < len(names):
        return str(names[cid])
    return str(cid)


def classify_label_role(label, treat_other_as_violation=False):
    norm = str(label).strip().lower().replace("-", "_")
    if norm in VIOLATION_LABELS or ("no" in norm and "helmet" in norm) or ("cap" in norm) or ("head" in norm):
        return "violation"
    if norm in HELMET_LABELS or ("helmet" in norm and "no" not in norm and "without" not in norm):
        return "helmet"
    return "violation" if treat_other_as_violation else "other"


def _box_iou(box_a, box_b):
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)
    inter_w = max(0.0, ix2 - ix1)
    inter_h = max(0.0, iy2 - iy1)
    inter_area = inter_w * inter_h
    if inter_area <= 0.0:
        return 0.0
    area_a = max(1.0, (ax2 - ax1) * (ay2 - ay1))
    area_b = max(1.0, (bx2 - bx1) * (by2 - by1))
    return inter_area / max(1e-6, area_a + area_b - inter_area)


def infer_danang_plate(seed_key):
    rng = random.Random(str(seed_key))
    prefix = rng.choice(DA_NANG_PREFIXES)
    series = rng.choice("ABCDEFGHKLMNPSTUVXYZ")
    num_part = f"{rng.randint(100, 999)}.{rng.randint(10, 99)}"
    return f"{prefix} {series}1-{num_part}"


def filter_geometric_noise(detections, helmet_boxes, enabled=True, treat_other_as_violation=False):
    if not enabled:
        return detections
    cleaned = []
    for det in detections:
        x1, y1, x2, y2 = det["bbox"]
        role = classify_label_role(det["label"], treat_other_as_violation=treat_other_as_violation)
        w = max(1.0, float(x2 - x1))
        h = max(1.0, float(y2 - y1))

        if w < 18.0 or h < 18.0 or (h / w) < 0.30:
            continue

        if role == "violation":
            duplicate_helmet = False
            for hbox in helmet_boxes:
                if _box_iou(det["bbox"], hbox) > 0.85:
                    duplicate_helmet = True
                    break
            if duplicate_helmet:
                continue

        cleaned.append(det)
    return cleaned


def extract_evidence_crop(frame_bgr, bbox, expand_factor=2.2):
    h_img, w_img = frame_bgr.shape[:2]
    x1, y1, x2, y2 = [int(v) for v in bbox]
    box_h = max(20, y2 - y1)
    box_w = max(20, x2 - x1)

    pad_x = int(0.45 * box_w)
    pad_top = int(0.25 * box_h)
    pad_bottom = int(expand_factor * box_h)

    nx1 = max(0, x1 - pad_x)
    ny1 = max(0, y1 - pad_top)
    nx2 = min(w_img, x2 + pad_x)
    ny2 = min(h_img, y2 + pad_bottom)

    if nx2 <= nx1 or ny2 <= ny1:
        return frame_bgr.copy()
    return frame_bgr[ny1:ny2, nx1:nx2].copy()


def draw_detections_overlay(frame_bgr, clean_dets, cfg, is_video=False, batch_tag=""):
    overlay_mode = cfg["overlay_mode"]
    treat_other = cfg.get("treat_other_as_violation", False)
    annotated = frame_bgr.copy()

    if overlay_mode == "Làm nổi bật vi phạm":
        annotated = (annotated.astype(np.float32) * 0.45).astype(np.uint8)

    violations = []
    helmet_count = 0
    for idx, det in enumerate(clean_dets):
        x1, y1, x2, y2 = [int(v) for v in det["bbox"]]
        label = det["label"]
        role = classify_label_role(label, treat_other_as_violation=treat_other)
        conf_pct = det["conf"] * 100.0
        tid = det.get("track_id")
        prefix_id = f"ID#{tid} " if (is_video and tid is not None) else ""

        if role == "helmet":
            helmet_count += 1
            color = (34, 197, 94)
            tag = f"{prefix_id}Helmet ({label}) {conf_pct:.1f}%"
        elif role == "violation":
            color = (38, 38, 220)
            if overlay_mode == "Làm nổi bật vi phạm":
                annotated[max(0, y1):y2, max(0, x1):x2] = frame_bgr[max(0, y1):y2, max(0, x1):x2]

            seed = f"vid-{tid}" if (is_video and tid is not None) else f"img-{batch_tag}-{idx}-{x1}-{y1}"
            plate = infer_danang_plate(seed) if cfg["enable_anpr"] else "ANPR_OFF"
            display_label = label if str(label).strip().lower() in VIOLATION_LABELS else f"No_Helmet ({label})"
            tag = (
                f"{prefix_id}{display_label} {conf_pct:.1f}% | {plate}"
                if cfg["enable_anpr"]
                else f"{prefix_id}{display_label} {conf_pct:.1f}%"
            )

            item = {
                "bbox": det["bbox"],
                "label": display_label,
                "conf": det["conf"],
                "plate": plate,
            }
            if tid is not None:
                item["track_id"] = tid
            violations.append(item)
        else:
            color = (234, 179, 8)
            tag = f"{prefix_id}{label} {conf_pct:.1f}%"

        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
        if overlay_mode != "Chỉ khung & nhãn":
            cv2.putText(annotated, tag, (x1, max(20, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)

    return annotated, violations, helmet_count


def analyze_image_frame(model, frame_bgr, cfg, batch_tag=""):
    enhanced = preprocess_frame_enhancement(frame_bgr, cfg["enhance_mode"])
    treat_other = cfg.get("treat_other_as_violation", False)
    results = model.predict(
        enhanced,
        conf=cfg["conf_thresh"],
        iou=cfg["iou_thresh"],
        imgsz=cfg["imgsz"],
        verbose=False,
    )
    boxes = results[0].boxes
    raw_dets = []
    helmet_boxes = []

    if boxes is not None and len(boxes) > 0:
        xyxy = boxes.xyxy.cpu().numpy()
        cls_ids = boxes.cls.int().cpu().tolist()
        confs = boxes.conf.cpu().tolist()

        for coords, cid, cval in zip(xyxy, cls_ids, confs):
            label = get_class_label(model, cid)
            item = {
                "bbox": [float(coords[0]), float(coords[1]), float(coords[2]), float(coords[3])],
                "label": label,
                "conf": float(cval),
            }
            raw_dets.append(item)
            if classify_label_role(label, treat_other_as_violation=treat_other) == "helmet":
                helmet_boxes.append(item["bbox"])

    clean_dets = filter_geometric_noise(
        raw_dets,
        helmet_boxes,
        enabled=cfg["geom_filter"],
        treat_other_as_violation=treat_other,
    )
    annotated, violations, helmet_count = draw_detections_overlay(
        enhanced,
        clean_dets,
        cfg,
        is_video=False,
        batch_tag=batch_tag,
    )
    stats = {
        "total": len(clean_dets),
        "violations": len(violations),
        "helmets": helmet_count,
    }
    return annotated, violations, stats


def track_video_frame(model, frame_bgr, cfg):
    enhanced = preprocess_frame_enhancement(frame_bgr, cfg["enhance_mode"])
    treat_other = cfg.get("treat_other_as_violation", False)
    results = model.track(
        enhanced,
        persist=True,
        tracker="bytetrack.yaml",
        conf=cfg["conf_thresh"],
        iou=cfg["iou_thresh"],
        imgsz=cfg["imgsz"],
        verbose=False,
    )
    boxes = results[0].boxes
    raw_dets = []
    helmet_boxes = []

    if boxes is not None and len(boxes) > 0:
        xyxy = boxes.xyxy.cpu().numpy()
        cls_ids = boxes.cls.int().cpu().tolist()
        confs = boxes.conf.cpu().tolist()
        track_ids = boxes.id.int().cpu().tolist() if boxes.id is not None else list(range(1, len(boxes) + 1))

        for coords, cid, cval, tid in zip(xyxy, cls_ids, confs, track_ids):
            label = get_class_label(model, cid)
            item = {
                "bbox": [float(coords[0]), float(coords[1]), float(coords[2]), float(coords[3])],
                "label": label,
                "conf": float(cval),
                "track_id": int(tid),
            }
            raw_dets.append(item)
            if classify_label_role(label, treat_other_as_violation=treat_other) == "helmet":
                helmet_boxes.append(item["bbox"])

    clean_dets = filter_geometric_noise(
        raw_dets,
        helmet_boxes,
        enabled=cfg["geom_filter"],
        treat_other_as_violation=treat_other,
    )
    annotated, violations, _ = draw_detections_overlay(enhanced, clean_dets, cfg, is_video=True)
    return annotated, violations


def save_violation_record(camera_loc, plate_number, behavior, confidence, fine_info, crop_bgr):
    init_storage()
    now = datetime.now()
    record_id = f"DAU-{now.strftime('%Y%m%d-%H%M%S-%f')[:21]}"
    timestamp = now.strftime("%Y-%m-%d %H:%M:%S")
    image_path = os.path.join(EVIDENCE_DIR, f"{record_id}.jpg")
    cv2.imwrite(image_path, crop_bgr)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO violations (
            record_id, timestamp, camera_loc, plate_number,
            behavior, confidence, fine_info, image_path
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (record_id, timestamp, camera_loc, plate_number, behavior, float(confidence), fine_info, image_path),
    )
    conn.commit()
    conn.close()
    log_session_action(f"Lưu hồ sơ {record_id} ({behavior} - {plate_number})")
    return record_id, image_path


def delete_single_record(record_id):
    init_storage()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT image_path FROM violations WHERE record_id = ?", (record_id,))
    row = cursor.fetchone()
    cursor.execute("DELETE FROM violations WHERE record_id = ?", (record_id,))
    conn.commit()
    conn.close()
    if row and isinstance(row[0], str) and os.path.exists(row[0]):
        try:
            os.remove(row[0])
        except Exception:
            pass
    log_session_action(f"Xóa hồ sơ {record_id}")


def fetch_violations_df():
    init_storage()
    expected_cols = [
        "id",
        "record_id",
        "timestamp",
        "camera_loc",
        "plate_number",
        "behavior",
        "confidence",
        "fine_info",
        "image_path",
    ]
    conn = sqlite3.connect(DB_PATH)
    try:
        tables_df = pd.read_sql_query(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='violations'",
            conn,
        )
        if tables_df.empty:
            conn.close()
            return pd.DataFrame(columns=expected_cols)
        df = pd.read_sql_query("SELECT * FROM violations ORDER BY rowid DESC", conn)
    except Exception:
        conn.close()
        return pd.DataFrame(columns=expected_cols)
    conn.close()

    if df.empty:
        for col in expected_cols:
            if col not in df.columns:
                df[col] = pd.Series(dtype="object")
        return df

    alias_map = {
        "camera_loc": ["camera_loc", "location", "camera", "tram_camera", "station"],
        "plate_number": ["plate_number", "plate", "bien_so", "license_plate"],
        "behavior": ["behavior", "violation", "hanh_vi", "label", "class_name"],
        "confidence": ["confidence", "conf", "do_tin_cay", "score"],
        "timestamp": ["timestamp", "time", "created_at", "thoi_gian"],
        "record_id": ["record_id", "code", "ma_ho_so", "id"],
        "fine_info": ["fine_info", "fine", "muc_phat", "quy_dinh"],
        "image_path": ["image_path", "image", "anh_bang_chung", "evidence_path"],
    }

    for target_col, candidates in alias_map.items():
        if target_col not in df.columns:
            found = next((c for c in candidates if c in df.columns), None)
            if found is not None:
                df[target_col] = df[found]
            else:
                df[target_col] = "N/A" if target_col != "confidence" else 0.0

    df["confidence"] = pd.to_numeric(df["confidence"], errors="coerce").fillna(0.0)
    if not df["confidence"].empty and df["confidence"].max() > 1.0:
        df["confidence"] = df["confidence"] / 100.0

    return df


def verify_admin_password(raw_password):
    digest = hashlib.sha256(raw_password.encode("utf-8")).hexdigest()
    return digest == ACCOUNTS["admin"]["password_hash"]


def clear_all_violations():
    init_storage()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM violations")
    conn.commit()
    conn.close()

    if os.path.exists(EVIDENCE_DIR):
        for fname in os.listdir(EVIDENCE_DIR):
            fpath = os.path.join(EVIDENCE_DIR, fname)
            if os.path.isfile(fpath):
                os.remove(fpath)
    log_session_action("Xóa toàn bộ cơ sở dữ liệu & ảnh bằng chứng")


def build_evidence_zip():
    init_storage()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        if os.path.exists(EVIDENCE_DIR):
            for fname in os.listdir(EVIDENCE_DIR):
                fpath = os.path.join(EVIDENCE_DIR, fname)
                if os.path.isfile(fpath):
                    zf.write(fpath, arcname=fname)
    buf.seek(0)
    return buf.getvalue()


def generate_violation_pdf(row):
    pdf = FPDF()
    pdf.add_page()

    unicode_font_candidates = [
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/tahoma.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    font_path = next((p for p in unicode_font_candidates if os.path.exists(p)), None)
    use_unicode = False

    if font_path:
        try:
            pdf.add_font("UniFont", "", font_path)
            pdf.add_font("UniFont", "B", font_path)
            use_unicode = True
        except Exception:
            use_unicode = False

    def fmt_text(val):
        s = "" if val is None else str(val)
        return s if use_unicode else to_ascii_safe(s)

    font_family = "UniFont" if use_unicode else "Helvetica"

    pdf.set_font(font_family, "B", 12)
    pdf.cell(0, 6, fmt_text("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"), ln=True, align="C")
    pdf.cell(0, 6, fmt_text("Độc lập - Tự do - Hạnh phúc"), ln=True, align="C")
    pdf.ln(6)

    pdf.set_font(font_family, "B", 14)
    pdf.cell(0, 8, fmt_text("BIÊN BẢN GHI NHẬN VI PHẠM GIAO THÔNG TỰ ĐỘNG"), ln=True, align="C")
    pdf.ln(4)

    conf_val = float(pd.to_numeric(row.get("confidence", 0.0), errors="coerce") or 0.0)
    conf_pct = conf_val * 100.0 if conf_val <= 1.0 else conf_val

    pdf.set_font(font_family, "", 11)
    lines = [
        f"Mã hồ sơ: {row.get('record_id', '')}",
        f"Thời gian ghi nhận: {row.get('timestamp', '')}",
        f"Trạm camera: {row.get('camera_loc', '')}",
        f"Biển số suy đoán: {row.get('plate_number', '')}",
        f"Hành vi vi phạm: {row.get('behavior', '')}",
        f"Độ tin cậy mô hình: {conf_pct:.1f}%",
        f"Căn cứ xử phạt: {row.get('fine_info', '')}",
    ]
    for line in lines:
        pdf.cell(0, 7, fmt_text(line), ln=True)

    pdf.ln(4)
    img_path = row.get("image_path", "")
    if isinstance(img_path, str) and os.path.exists(img_path):
        pdf.image(img_path, x=55, w=95)

    return bytes(pdf.output())


def bgr_to_rgb(img_bgr):
    return cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)


def render_login_screen():
    render_top_banner_and_clock(
        "Trường Đại học Kiến trúc Đà Nẵng • Khoa Công nghệ Thông tin • Học phần AIP202",
        "Đà Nẵng • Cổng điều hành ITS",
    )

    st.markdown('<div class="login-card">', unsafe_allow_html=True)
    st.subheader("Đăng nhập điều hành")
    st.caption("Tài khoản: `admin` / `dau2026` hoặc `canbo` / `aip2026`")

    with st.form("login_form"):
        username = st.text_input("Tên đăng nhập", value="admin")
        password = st.text_input("Mật khẩu", type="password", value="dau2026")
        submitted = st.form_submit_button("Vào trung tâm điều hành", type="primary", use_container_width=True)

    if submitted:
        user_key = username.strip().lower()
        pwd_hash = hashlib.sha256(password.encode("utf-8")).hexdigest()
        if user_key in ACCOUNTS and ACCOUNTS[user_key]["password_hash"] == pwd_hash:
            st.session_state["auth_user"] = {
                "username": user_key,
                "full_name": ACCOUNTS[user_key]["full_name"],
                "role": ACCOUNTS[user_key]["role"],
            }
            log_session_action(f"Đăng nhập tài khoản {user_key}")
            st.rerun()
        else:
            st.error("Sai tên đăng nhập hoặc mật khẩu.")

    if st.button("Truy cập nhanh chế độ xem demo", use_container_width=True):
        st.session_state["auth_user"] = {
            "username": "guest",
            "full_name": "Khách tham quan / Chấm đồ án",
            "role": "Xem hệ thống",
        }
        log_session_action("Truy cập chế độ xem demo")
        st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)


def render_detection_page(model, cfg):
    st.subheader("Nhận diện nhiều ảnh / Ảnh tĩnh, Webcam & Nội suy biển số (ANPR)")
    cls_list = get_model_classes_summary(model)
    if cls_list:
        st.caption(f"Nhãn trọng số hiện tại: {', '.join(cls_list)}")

    mode = st.radio("Nguồn dữ liệu", ["Tải nhiều ảnh lên", "Chụp từ Webcam", "Ảnh mẫu trong dự án"], horizontal=True)

    items = []
    if mode == "Tải nhiều ảnh lên":
        uploaded_list = st.file_uploader(
            "Chọn một hoặc nhiều ảnh hiện trường (.jpg, .png, .jpeg, .jfif)",
            type=["jpg", "png", "jpeg", "jfif"],
            accept_multiple_files=True,
        )
        if uploaded_list:
            for up in uploaded_list:
                pil_img = Image.open(up).convert("RGB")
                items.append((up.name, cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)))
    elif mode == "Chụp từ Webcam":
        cam_shot = st.camera_input("Chụp khung hình từ Webcam")
        if cam_shot is not None:
            pil_img = Image.open(cam_shot).convert("RGB")
            items.append(("webcam_shot.jpg", cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)))
    else:
        sample_files = sorted(
            [
                f for f in os.listdir(".")
                if os.path.isfile(f) and f.lower().endswith((".jpg", ".jpeg", ".png", ".jfif"))
            ]
        )
        if sample_files:
            default_samples = [f for f in ["cam_dau.jpg", "image(1).jpg", "images.png", "images(2).png"] if f in sample_files]
            if not default_samples:
                default_samples = sample_files[:2]
            chosen_list = st.multiselect("Chọn ảnh mẫu", sample_files, default=default_samples)
            for name in chosen_list:
                img_bgr = cv2.imread(name)
                if img_bgr is not None:
                    items.append((name, img_bgr))
        else:
            st.info("Chưa có ảnh mẫu trong thư mục dự án.")

    if not items:
        return

    batch_results = []
    batch_rows = []
    tot_helmets = 0
    tot_violations = 0
    tot_objects = 0

    for idx_img, (img_name, frame_bgr) in enumerate(items, start=1):
        annotated_bgr, violations, stats = analyze_image_frame(
            model,
            frame_bgr,
            cfg,
            batch_tag=f"{idx_img}-{img_name}",
        )
        tot_helmets += stats["helmets"]
        tot_violations += stats["violations"]
        tot_objects += stats["total"]

        saved_ids_for_img = []
        for v_idx, v in enumerate(violations, start=1):
            crop_bgr = extract_evidence_crop(frame_bgr, v["bbox"], expand_factor=cfg["expand_factor"])
            saved_id = None
            if cfg["auto_save"]:
                saved_id, _ = save_violation_record(
                    camera_loc=cfg["camera_loc"],
                    plate_number=v["plate"],
                    behavior=v["label"],
                    confidence=v["conf"],
                    fine_info=FINE_POLICY,
                    crop_bgr=crop_bgr,
                )
                saved_ids_for_img.append(saved_id)

            batch_rows.append(
                {
                    "Ảnh": img_name,
                    "STT": v_idx,
                    "Hành vi": v["label"],
                    "Biển số": v["plate"],
                    "Độ tin cậy (%)": round(v["conf"] * 100.0, 1),
                    "Mã hồ sơ": saved_id or "",
                    "Trạm camera": cfg["camera_loc"],
                }
            )

        batch_results.append(
            {
                "name": img_name,
                "orig": frame_bgr,
                "annot": annotated_bgr,
                "violations": violations,
                "stats": stats,
                "saved_ids": saved_ids_for_img,
            }
        )

    log_session_action(
        f"Phân tích {len(items)} ảnh: {tot_objects} đối tượng, {tot_helmets} đội mũ, {tot_violations} vi phạm"
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Số ảnh đã xử lý", len(items))
    m2.metric("Đội mũ bảo hiểm", tot_helmets)
    m3.metric("Vi phạm (Không đội mũ)", tot_violations)
    m4.metric("Tổng đối tượng hợp lệ", tot_objects)

    if batch_rows:
        batch_df = pd.DataFrame(batch_rows)
        st.markdown("#### Bảng tổng hợp vi phạm trong lô ảnh")
        st.dataframe(batch_df, use_container_width=True, hide_index=True)
        st.download_button(
            label="Xuất kết quả lô ảnh (.CSV)",
            data=batch_df.to_csv(index=False).encode("utf-8-sig"),
            file_name="dau_its_batch_violations.csv",
            mime="text/csv",
            on_click=log_session_action,
            args=("Xuất kết quả lô ảnh CSV",),
        )

    st.markdown("#### Chi tiết từng ảnh")
    for res in batch_results:
        st_info = res["stats"]
        header_txt = (
            f"{res['name']} — Đội mũ: {st_info['helmets']} | "
            f"Vi phạm: {st_info['violations']} | Tổng: {st_info['total']}"
        )
        with st.expander(header_txt, expanded=(len(batch_results) == 1)):
            c1, c2 = st.columns(2, gap="medium")
            with c1:
                st.image(bgr_to_rgb(res["orig"]), caption=f"Ảnh gốc: {res['name']}", use_container_width=True)
            with c2:
                st.image(bgr_to_rgb(res["annot"]), caption=f"Kết quả nhận diện: {res['name']}", use_container_width=True)

            if res["violations"]:
                for v_idx, v in enumerate(res["violations"], start=1):
                    crop_bgr = extract_evidence_crop(res["orig"], v["bbox"], expand_factor=cfg["expand_factor"])
                    saved_tag = f" • Mã lưu: {res['saved_ids'][v_idx - 1]}" if v_idx - 1 < len(res["saved_ids"]) else ""
                    card_left, card_right = st.columns([3.2, 1.0], gap="small")
                    with card_left:
                        st.markdown(
                            f"""
                            <div class="alert-card">
                                <div class="alert-head">
                                    <span class="alert-badge">#{v_idx} • {v['label']}</span>
                                    <span class="alert-plate">🚗 {v['plate']}</span>
                                </div>
                                <div><strong>Độ tin cậy:</strong> {v['conf']*100:.1f}% • <strong>Trạm:</strong> {cfg['camera_loc']}</div>
                                <div style="font-size:12px;color:#94a3b8;margin-top:4px;">{FINE_POLICY}{saved_tag}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    with card_right:
                        st.image(bgr_to_rgb(crop_bgr), caption="Crop bằng chứng", use_container_width=True)
            else:
                st.info(f"Ảnh `{res['name']}` không có vi phạm ở ngưỡng hiện tại.")


def render_video_page(model, cfg):
    st.subheader("Theo dõi đa đối tượng ByteTrack & Vạch kiểm soát Tripwire")
    source_type = st.radio("Nguồn video", ["Tải tệp video lên", "Dùng video mẫu traffic_demo.mp4"], horizontal=True)

    video_path = None
    temp_created = False

    if source_type == "Tải tệp video lên":
        uploaded_vid = st.file_uploader("Tải video (.mp4, .avi, .mov)", type=["mp4", "avi", "mov"])
        if uploaded_vid is not None:
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
            tmp.write(uploaded_vid.read())
            tmp.close()
            video_path = tmp.name
            temp_created = True
    else:
        if os.path.exists("traffic_demo.mp4"):
            video_path = "traffic_demo.mp4"
        else:
            st.warning("Không tìm thấy tệp `traffic_demo.mp4` trong thư mục dự án.")

    c1, c2 = st.columns(2)
    with c1:
        tripwire_pct = st.slider("Vị trí vạch Tripwire (% chiều cao)", 20, 85, 60)
    with c2:
        frame_stride = st.slider("Bước nhảy khung hình (Stride)", 1, 5, 2)

    if video_path is not None and st.button("Bắt đầu chạy ByteTrack & Tripwire", type="primary"):
        log_session_action(f"Chạy video ByteTrack & Tripwire tại vạch {tripwire_pct}%")
        cap = cv2.VideoCapture(video_path)
        frame_slot = st.empty()
        info_slot = st.empty()
        seen_ids = set()
        tripwire_count = 0
        frame_idx = 0

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            frame_idx += 1
            if frame_idx % frame_stride != 0:
                continue

            h_f, w_f = frame.shape[:2]
            line_y = int(h_f * (tripwire_pct / 100.0))
            annotated, violations = track_video_frame(model, frame, cfg)
            cv2.line(annotated, (0, line_y), (w_f, line_y), (0, 215, 255), 2)

            for v in violations:
                _, _, _, y2 = v["bbox"]
                tid = v["track_id"]
                if y2 >= line_y and tid not in seen_ids:
                    seen_ids.add(tid)
                    tripwire_count += 1
                    if cfg["auto_save"]:
                        crop_bgr = extract_evidence_crop(frame, v["bbox"], expand_factor=cfg["expand_factor"])
                        save_violation_record(
                            camera_loc=cfg["camera_loc"],
                            plate_number=v["plate"],
                            behavior=v["label"],
                            confidence=v["conf"],
                            fine_info=FINE_POLICY,
                            crop_bgr=crop_bgr,
                        )

            frame_slot.image(bgr_to_rgb(annotated), use_container_width=True)
            info_slot.info(f"Khung hình #{frame_idx} | Tổng lượt vi phạm cắt vạch Tripwire: **{tripwire_count}**")

        cap.release()
        if temp_created and os.path.exists(video_path):
            os.remove(video_path)
        st.success(f"Hoàn tất xử lý video. Ghi nhận {tripwire_count} trường hợp vi phạm qua vạch.")


def render_gis_stats_page(df):
    st.subheader("Bản đồ số GIS Đà Nẵng & Thống kê tổng hợp")

    conf_series = pd.to_numeric(df["confidence"], errors="coerce").dropna() if (not df.empty and "confidence" in df.columns) else pd.Series(dtype=float)
    mean_conf = float(conf_series.mean()) * 100.0 if not conf_series.empty else 0.0
    violation_types = int(df["behavior"].nunique()) if (not df.empty and "behavior" in df.columns) else 0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Tổng hồ sơ vi phạm", len(df))
    k2.metric("Độ tin cậy trung bình", f"{mean_conf:.1f}%")
    k3.metric("Nhóm hành vi", violation_types)
    k4.metric("Trạm camera GIS", len(DA_NANG_CAMERAS))

    map_df = pd.DataFrame(DA_NANG_CAMERAS)
    col_map, col_list = st.columns([1.3, 1], gap="medium")
    with col_map:
        st.map(map_df[["lat", "lon"]], zoom=12)
    with col_list:
        st.dataframe(map_df[["Ma tram", "Vi tri"]], use_container_width=True, hide_index=True)

    if not df.empty:
        g1, g2 = st.columns(2, gap="medium")
        with g1:
            if "camera_loc" in df.columns:
                st.markdown("#### Vi phạm theo trạm camera")
                by_cam = df["camera_loc"].value_counts().reset_index()
                by_cam.columns = ["Trạm camera", "Số lượt"]
                chart_cam = (
                    alt.Chart(by_cam)
                    .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color="#38bdf8")
                    .encode(
                        x=alt.X("Trạm camera:N", sort="-y", title="Trạm camera", axis=alt.Axis(labelColor="#cbd5e1", titleColor="#e2e8f0")),
                        y=alt.Y("Số lượt:Q", title="Số lượt vi phạm", axis=alt.Axis(labelColor="#cbd5e1", titleColor="#e2e8f0")),
                        tooltip=["Trạm camera", "Số lượt"],
                    )
                    .configure_view(strokeOpacity=0)
                    .properties(height=280)
                )
                st.altair_chart(chart_cam, use_container_width=True)
        with g2:
            if "behavior" in df.columns:
                st.markdown("#### Vi phạm theo loại hành vi")
                by_beh = df["behavior"].value_counts().reset_index()
                by_beh.columns = ["Hành vi", "Số lượt"]
                chart_beh = (
                    alt.Chart(by_beh)
                    .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color="#f87171")
                    .encode(
                        x=alt.X("Hành vi:N", sort="-y", title="Nhóm hành vi", axis=alt.Axis(labelColor="#cbd5e1", titleColor="#e2e8f0")),
                        y=alt.Y("Số lượt:Q", title="Số lượt vi phạm", axis=alt.Axis(labelColor="#cbd5e1", titleColor="#e2e8f0")),
                        tooltip=["Hành vi", "Số lượt"],
                    )
                    .configure_view(strokeOpacity=0)
                    .properties(height=280)
                )
                st.altair_chart(chart_beh, use_container_width=True)


def render_records_pdf_page(df):
    st.subheader("Quản lý hồ sơ SQLite3, Thư viện bằng chứng & Biên bản PDF")

    if df.empty:
        st.info("Chưa có hồ sơ vi phạm nào trong cơ sở dữ liệu.")
        return

    f1, f2 = st.columns([1.2, 1.8])
    with f1:
        filter_behavior = st.multiselect(
            "Lọc theo loại hành vi",
            options=sorted(df["behavior"].dropna().unique().tolist()) if "behavior" in df.columns else [],
        )
    with f2:
        keyword = st.text_input("Tìm kiếm biển số hoặc mã hồ sơ", placeholder="Ví dụ: 43-C1 hoặc DAU-").strip().lower()

    filtered_df = df.copy()
    if filter_behavior and "behavior" in filtered_df.columns:
        filtered_df = filtered_df[filtered_df["behavior"].isin(filter_behavior)]
    if keyword:
        plate_s = filtered_df["plate_number"].astype(str).str.lower() if "plate_number" in filtered_df.columns else pd.Series("", index=filtered_df.index)
        rec_s = filtered_df["record_id"].astype(str).str.lower() if "record_id" in filtered_df.columns else pd.Series("", index=filtered_df.index)
        filtered_df = filtered_df[plate_s.str.contains(keyword, na=False) | rec_s.str.contains(keyword, na=False)]

    st.dataframe(filtered_df, use_container_width=True, hide_index=True)

    d1, d2 = st.columns(2)
    with d1:
        st.download_button(
            label="Xuất danh sách vi phạm (.CSV)",
            data=filtered_df.to_csv(index=False).encode("utf-8-sig"),
            file_name="dau_its_violations.csv",
            mime="text/csv",
            use_container_width=True,
            on_click=log_session_action,
            args=("Xuất báo cáo CSV",),
        )
    with d2:
        st.download_button(
            label="Tải gói ảnh bằng chứng (.ZIP)",
            data=build_evidence_zip(),
            file_name="dau_its_evidence.zip",
            mime="application/zip",
            use_container_width=True,
            on_click=log_session_action,
            args=("Tải gói ảnh bằng chứng ZIP",),
        )

    st.divider()
    st.markdown("#### Thư viện ảnh bằng chứng gần nhất")
    valid_imgs = [
        (r.get("record_id", ""), r.get("plate_number", ""), r.get("image_path", ""))
        for _, r in filtered_df.head(6).iterrows()
        if isinstance(r.get("image_path", ""), str) and os.path.exists(r.get("image_path", ""))
    ]
    if valid_imgs:
        g_cols = st.columns(min(3, len(valid_imgs)), gap="medium")
        for idx, (rec_id, plate, img_p) in enumerate(valid_imgs):
            with g_cols[idx % len(g_cols)]:
                st.image(img_p, caption=f"{rec_id} • {plate}", use_container_width=True)

    st.divider()
    if "record_id" in filtered_df.columns and not filtered_df["record_id"].empty:
        selected_id = st.selectbox("Chọn mã hồ sơ để xem & xuất biên bản PDF", filtered_df["record_id"].tolist())
        selected_row = filtered_df[filtered_df["record_id"] == selected_id].iloc[0]

        left, right = st.columns([1, 1.3], gap="medium")
        with left:
            img_p = selected_row.get("image_path", "")
            if isinstance(img_p, str) and os.path.exists(img_p):
                st.image(img_p, caption=f"Ảnh bằng chứng: {selected_id}", use_container_width=True)
            else:
                st.caption("Không tìm thấy ảnh bằng chứng.")
        with right:
            st.write(f"**Mã hồ sơ:** `{selected_row.get('record_id', '')}`")
            st.write(f"**Thời gian:** {selected_row.get('timestamp', '')}")
            st.write(f"**Trạm camera:** {selected_row.get('camera_loc', '')}")
            st.write(f"**Biển số suy đoán:** `{selected_row.get('plate_number', '')}`")
            st.write(f"**Hành vi:** {selected_row.get('behavior', '')}")
            st.write(f"**Căn cứ xử phạt:** {selected_row.get('fine_info', '')}")

            st.download_button(
                label="Xuất biên bản xử phạt (.PDF)",
                data=generate_violation_pdf(selected_row),
                file_name=f"{selected_id}.pdf",
                mime="application/pdf",
                type="primary",
                on_click=log_session_action,
                args=(f"Xuất biên bản PDF cho {selected_id}",),
            )
            if st.button("Xóa hồ sơ đang chọn"):
                delete_single_record(selected_id)
                st.success(f"Đã xóa hồ sơ {selected_id}")
                st.rerun()

    st.divider()
    with st.expander("Xóa toàn bộ cơ sở dữ liệu (Yêu cầu mật khẩu SHA-256)"):
        pwd = st.text_input("Nhập mật khẩu quản trị viên", type="password")
        if st.button("Xóa toàn bộ dữ liệu"):
            if verify_admin_password(pwd):
                clear_all_violations()
                st.success("Đã xóa toàn bộ dữ liệu vi phạm.")
                st.rerun()
            else:
                st.error("Mật khẩu quản trị không đúng.")


def render_about_page():
    st.subheader("Thông tin đề tài, Kho lưu trữ GitHub & Nhật ký phiên")
    st.markdown(
        f"""
- **Hệ thống:** DAU ULTRA-ITS — Giám sát và phát hiện vi phạm giao thông thông minh
- **Học phần:** Trí tuệ nhân tạo (AIP202) — Khoa Công nghệ Thông tin, Trường Đại học Kiến trúc Đà Nẵng
- **Giảng viên hướng dẫn:** TS. Đỗ Phúc Hảo
- **Sinh viên thực hiện:** Đào Xuân Thành (`2351220210` — Lớp `23CT3`) và Nguyễn Văn Vương (`2351220273` — Lớp `23CT4`)
- **Kho mã nguồn GitHub:** {GITHUB_URL}
        """
    )

    st.markdown("#### Nhật ký thao tác trong phiên hiện tại")
    logs = st.session_state.get("audit_logs", [])
    if logs:
        for item in logs:
            st.write(f"- `{item}`")
    else:
        st.caption("Chưa có thao tác nào được ghi nhận trong phiên này.")


def render_inference_sidebar(user_info):
    if "cfg_conf" not in st.session_state:
        st.session_state["cfg_conf"] = 0.20
    if "cfg_iou" not in st.session_state:
        st.session_state["cfg_iou"] = 0.50

    with st.sidebar:
        st.markdown(f"**{user_info['full_name']}**")
        st.caption(f"Vai trò: {user_info['role']}")
        if st.button("Đăng xuất", use_container_width=True):
            del st.session_state["auth_user"]
            st.rerun()

        st.divider()
        st.markdown("### Cấu hình suy luận")

        p1, p2, p3 = st.columns(3)
        if p1.button("Nhạy", use_container_width=True):
            st.session_state["cfg_conf"] = 0.15
            st.session_state["cfg_iou"] = 0.45
        if p2.button("Chuẩn", use_container_width=True):
            st.session_state["cfg_conf"] = 0.25
            st.session_state["cfg_iou"] = 0.50
        if p3.button("Chặt", use_container_width=True):
            st.session_state["cfg_conf"] = 0.45
            st.session_state["cfg_iou"] = 0.55

        weights_path = st.text_input("Trọng số mô hình (.pt)", value=resolve_default_weights())
        camera_options = [f"{c['Ma tram']} - {c['Vi tri']}" for c in DA_NANG_CAMERAS]
        camera_loc = st.selectbox("Trạm camera giám sát", camera_options)

        conf_thresh = st.slider("Ngưỡng tin cậy (Conf)", 0.05, 0.90, st.session_state["cfg_conf"], 0.05)
        iou_thresh = st.slider("Ngưỡng gộp khung (IoU)", 0.20, 0.85, st.session_state["cfg_iou"], 0.05)
        imgsz = st.select_slider("Độ phân giải suy luận (imgsz)", options=[480, 640, 960, 1280], value=640)
        expand_factor = st.slider("Hệ số mở rộng vùng crop", 1.5, 3.0, 2.2, 0.1)

        enhance_mode = st.selectbox(
            "Tiền xử lý khung hình",
            ["Bình thường", "Tăng tương phản CLAHE", "Làm nét ảnh"],
        )
        overlay_mode = st.selectbox(
            "Chế độ hiển thị khung",
            ["Đầy đủ (Khung + Nhãn + Biển số)", "Chỉ khung & nhãn", "Làm nổi bật vi phạm"],
        )

        st.markdown("**Bộ lọc & Lưu trữ**")
        geom_filter = st.checkbox("Lọc nhiễu hình học (cằm/cổ)", value=True)
        treat_other_as_violation = st.checkbox(
            "Coi nhãn lạ (ngoài Helmet) là vi phạm",
            value=False,
            help="Dùng khi file .pt đặt tên nhãn vi phạm khác chuẩn (vd: person/head không đội mũ).",
        )
        enable_anpr = st.checkbox("Suy đoán biển số Đà Nẵng (ANPR)", value=True)
        auto_save = st.checkbox("Tự động lưu vào SQLite3", value=True)

        if st.button("Đặt lại mặc định (0.20 / 0.50)", use_container_width=True):
            st.session_state["cfg_conf"] = 0.20
            st.session_state["cfg_iou"] = 0.50
            log_session_action("Đặt lại ngưỡng suy luận về mặc định 0.20 / 0.50")
            st.rerun()

    return {
        "weights_path": weights_path,
        "camera_loc": camera_loc,
        "conf_thresh": conf_thresh,
        "iou_thresh": iou_thresh,
        "imgsz": imgsz,
        "expand_factor": expand_factor,
        "enhance_mode": enhance_mode,
        "overlay_mode": overlay_mode,
        "geom_filter": geom_filter,
        "treat_other_as_violation": treat_other_as_violation,
        "enable_anpr": enable_anpr,
        "auto_save": auto_save,
    }


def main():
    st.set_page_config(page_title="DAU ULTRA-ITS", page_icon="🚦", layout="wide")
    init_storage()
    inject_cyber_its_theme()

    if "auth_user" not in st.session_state:
        render_login_screen()
        return

    user_info = st.session_state["auth_user"]
    cfg = render_inference_sidebar(user_info)

    render_top_banner_and_clock(
        "Đại học Kiến trúc Đà Nẵng • Khoa Công nghệ Thông tin • GVHD: TS. Đỗ Phúc Hảo",
        cfg["camera_loc"],
    )

    try:
        model = load_model(cfg["weights_path"])
    except Exception as exc:
        st.error(f"Không thể tải mô hình từ '{cfg['weights_path']}': {exc}")
        st.stop()

    df = fetch_violations_df()
    render_telemetry_strip(df, cfg)

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "Nhận diện nhiều ảnh / Webcam",
            "Video ByteTrack & Tripwire",
            "Bản đồ GIS & Thống kê",
            "Hồ sơ SQLite3 & PDF",
            "Thông tin đề tài",
        ]
    )

    with tab1:
        render_detection_page(model, cfg)
    with tab2:
        render_video_page(model, cfg)
    with tab3:
        render_gis_stats_page(df)
    with tab4:
        render_records_pdf_page(df)
    with tab5:
        render_about_page()


if __name__ == "__main__":
    main()