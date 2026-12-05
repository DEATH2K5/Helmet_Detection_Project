# DAU ULTRA-ITS — Hệ thống Giám sát và Phát hiện Vi phạm Giao thông Thông minh

Đồ án học phần **Trí tuệ nhân tạo (AIP202)** — Khoa Công nghệ Thông tin, **Trường Đại học Kiến trúc Đà Nẵng (DAU)**.

- **Giảng viên hướng dẫn:** TS. Đỗ Phúc Hảo
- **Sinh viên thực hiện:** Đào Xuân Thành (`2351220210`) — Nguyễn Văn Vương (`2351220273`) — Lớp `23CT3`
- **Kho mã nguồn GitHub:** https://github.com/DEATH2K5/Helmet_Detection_Project

## Chức năng chính
1. **Nhận diện ảnh tĩnh, Webcam & ANPR:** Phát hiện nhóm nhãn (`Helmet`, `No_Helmet`, `Fashion_Cap`), lọc nhiễu hình học và suy đoán biển số khu vực Đà Nẵng.
2. **Theo dõi đa đối tượng & Tripwire:** Theo dõi đối tượng qua video bằng ByteTrack (`persist=True`) kết hợp vạch kiểm soát quang học Tripwire.
3. **Bản đồ số GIS & Thống kê:** Hiển thị các điểm camera tại TP. Đà Nẵng cùng biểu đồ thống kê vi phạm theo trạm và hành vi.
4. **Quản lý hồ sơ & Xuất báo cáo:** Lưu hồ sơ trên SQLite3 (`dau_its_enterprise.db`), xác thực xóa dữ liệu bằng SHA-256, xuất `.CSV`, tải gói ảnh bằng chứng `.ZIP` và xuất biên bản `.PDF`.
5. **Huấn luyện, kiểm thử & đánh giá mô hình:** Cung cấp đầy đủ các script `train.py`, `test_model.py` và `evaluate.py`.

## Cài đặt và chạy ứng dụng
```bash
pip install -r requirements.txt
streamlit run app.py