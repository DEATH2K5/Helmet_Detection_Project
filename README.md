# 🚔 HỆ THỐNG GIÁM SÁT VI PHẠM MŨ BẢO HIỂM THỜI GIAN THỰC
### Real-Time Helmet Violation Detection System

> Ứng dụng trí tuệ nhân tạo (Computer Vision) kết hợp mạng nơ-ron tích chập YOLOv8 và giao diện Web Streamlit nhằm phát hiện, phân loại hành vi không đội mũ bảo hiểm của người điều khiển xe mô tô / xe gắn máy qua hình ảnh camera giám sát giao thông.

---

## 🎓 Thông Tin Đề Tài & Tác Giả
- **Sinh viên thực hiện:** Dao Xuan Thanh
- **Giảng viên hướng dẫn:** TS. Đỗ Phúc Hảo
- **Học phần:** Trí tuệ Nhân tạo (AIP202)
- **Đơn vị đào tạo:** Khoa Công nghệ Thông tin – Trường Đại học Kiến trúc Đà Nẵng (DAU)

---

## 📌 Tính Năng Cốt Lõi
- **Phát hiện đối tượng thời gian thực (AI Inference):** Nhận diện người tham gia giao thông và phân loại trạng thái:
  - `HOP LE (CO MU)`: Khung màu xanh lá cây.
  - `VI PHAM (KHONG DOI MU)`: Khung màu đỏ.
- **Khử trùng lặp & lọc hình học:** Tự động lọc bỏ các khung nhận diện nhầm ở cằm/cổ của người đã đội mũ, loại bỏ đối tượng ngoại lai.
- **Cảnh báo âm thanh tức thì:** Tự động kích hoạt còi báo động khi phát hiện trường hợp vi phạm.
- **Trích xuất & lưu trữ bằng chứng:** Tự động cắt (crop) vùng đầu người vi phạm, gắn mã định danh biên bản (`VP_YYYYMMDD_HHMMSS`) và lưu vào thư mục `evidence_photos/`.
- **Thống kê trực quan (Dashboard):** 4 thẻ KPI tổng kết luồng dữ liệu kèm biểu đồ cột trực quan hóa tỷ lệ chấp hành luật giao thông.
- **Xuất dữ liệu & Báo cáo:**
  - Xuất bảng nhật ký vi phạm ra file Excel/CSV (`.csv`).
  - Đóng gói toàn bộ ảnh bằng chứng hiện trường thành file nén `.ZIP`.
- **Evidence Gallery:** Hiển thị danh sách các trường hợp vi phạm kèm mốc thời gian ngay trên giao diện web.

---

## 🛠 Công Nghệ & Thư Viện Sử Dụng
- **Ngôn ngữ lập trình:** Python 3.10+
- **Mô hình AI cốt lõi:** YOLOv8n (Object Detection - Ultralytics)
- **Giao diện người dùng (Dashboard UI):** Streamlit
- **Xử lý ảnh & Thị giác máy tính:** OpenCV (`cv2`), Pillow (`PIL`)
- **Xử lý số liệu & Xuất file:** NumPy, Pandas, Zipfile

---

## 📂 Cấu Trúc Thư Mục Dự Án
```text
Helmet_Detection_Project/
│
├── models/
│   └── best.pt               # Trọng số mô hình YOLOv8n đã huấn luyện
├── evidence_photos/          # Thư mục tự động lưu ảnh cắt vùng vi phạm
├── app.py                    # Mã nguồn chính của ứng dụng Streamlit
├── requirements.txt          # Danh sách các thư viện phụ thuộc
└── README.md                 # Tài liệu hướng dẫn đồ án