# DAU ULTRA-ITS — Hệ thống Giám sát và Phát hiện Vi phạm Giao thông Thông minh

Đồ án học phần **Trí tuệ nhân tạo (AIP202)** — Khoa Công nghệ Thông tin, **Trường Đại học Kiến trúc Đà Nẵng (DAU)**.

- **Giảng viên hướng dẫn:** TS. Đỗ Phúc Hảo
- **Sinh viên thực hiện:** Đào Xuân Thành (2351220210) — Nguyễn Văn Vương (2351220273) — Lớp `23CT3`
- **Kho mã nguồn GitHub:** https://github.com/DEATH2K5/Helmet_Detection_Project

## Chức năng chính
1. Nhận diện ảnh tĩnh và Webcam (`Helmet`, `No_Helmet`, `Fashion_Cap`), lọc nhiễu hình học và suy đoán biển số khu vực Đà Nẵng.
2. Theo dõi đa đối tượng ByteTrack (`persist=True`) kết hợp vạch kiểm soát quang học Tripwire trên luồng video.
3. Bản đồ số GIS 5 nút giao tại TP. Đà Nẵng và thống kê vi phạm trực quan.
4. Lưu trữ hồ sơ trên cơ sở dữ liệu `dau_its_enterprise.db` (SQLite3), xác thực xóa dữ liệu bằng SHA-256, xuất `.CSV`, nén ảnh `.ZIP` và xuất biên bản `.PDF`.

## Cài đặt và chạy ứng dụng
```bash
pip install -r requirements.txt
streamlit run app.py