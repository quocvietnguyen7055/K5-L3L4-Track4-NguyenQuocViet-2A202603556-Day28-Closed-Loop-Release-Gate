# Phản tư và khai báo sử dụng AI · Lab Day 28 (Buổi 13)

## 1. Khai báo sử dụng công cụ AI

- Công cụ đã dùng: ChatGPT (Codex).
- Mục đích: hỗ trợ triển khai các hàm CP1–CP5, đề xuất chính sách điều khiển, đọc kết quả và soạn báo cáo tiếng Việt. Tôi đã chạy kiểm thử và bộ chấm công khai để kiểm chứng kết quả.

## 2. Kiểm chứng độc lập

- Chạy `python -m pytest -q -p no:cacheprovider`: **26 kiểm thử đạt**. Chạy `python evaluate.py`: **70,00/70,00 điểm** trên fixture công khai P1/P2. Đặc biệt, kiểm tra B1 với `[20, 22, 24, 42]` ms cho tỷ lệ rớt `0,25`, và B4 với `0,90 → 0,58` cho mức suy giảm `+0,32`. Thử thách mở đạt 15/15 trên preview; cần đánh giá lại khi có Release Pack E1–E5.
