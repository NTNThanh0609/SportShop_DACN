# Kế hoạch đánh giá gợi ý (khớp đề cương)

Chức năng `recommender.services.recommend(needs)` lọc điều kiện bắt buộc, xếp hạng điểm và trả tối đa 3 sản phẩm cơ sở khác nhau. `recommend(needs, baseline=True)` dùng cùng bộ lọc và dữ liệu nhưng xếp theo giá tăng dần.

## Dữ liệu và nhãn
- Dự kiến khoảng 60 sản phẩm cơ sở, 30 vợt cầu lông và 30 giày đá bóng (chưa tính biến thể SKU). `seed_demo` CHỈ tạo 8 sản phẩm giả lập để chạy thử.
- Chuẩn bị 30 tình huống nhu cầu: 10 để phát triển quy tắc, 20 để đánh giá cuối (10 mỗi nhóm).
- Nhãn `phù hợp/không phù hợp` phải được tạo độc lập TRƯỚC khi xem thứ hạng của thuật toán, dựa trên nhu cầu và thông số nguồn. Nếu do bản thân tự gán, ghi rõ giới hạn đánh giá.
- Chốt phiên bản quy tắc/trọng số trước đánh giá cuối; thay đổi sau đó phải ghi nhận và không gọi tập đã dùng hiệu chỉnh là đánh giá độc lập.

## Chỉ số
- Ràng buộc bắt buộc: số kết quả vượt ngân sách, sai loại, sai cỡ/sân, hoặc hết hàng phải là 0 trong bộ kiểm thử.
- Giải thích: số lý do khớp sai thuộc tính phải là 0 trong bộ kiểm thử.
- Precision@3 = số sản phẩm được gán nhãn phù hợp trong 3 kết quả đầu / 3.
- Chỉ tính Precision@3 cho tình huống có ít nhất ba sản phẩm cơ sở đủ điều kiện và có nhãn đầy đủ; trường hợp khác thống kê riêng.
- Tính trung bình Precision@3 trên cùng tập tình huống cho cả phương án xếp hạng điểm và baseline xếp theo giá.
- Ghi thời gian thực thi, số lần đo, CPU/RAM, DB engine, số SKU và cấu hình dữ liệu.

## Biểu mẫu tình huống (tự tạo)
| Mã | Nhóm | Ngân sách | Cỡ | Sân | Ưu tiên 1 | Ưu tiên 2 | Các Product được gán phù hợp | Ghi chú nguồn |
|--|--|--:|--|--|--|--|--|--|
| R01 | racket | 800000 | - | - | beginner | practice | (tự điền) | (tự điền) |
| S01 | shoes | 800000 | 42 | TF | low | synthetic | (tự điền) | (tự điền) |

Không tự điền nhãn/độ chính xác từ điểm thuật toán.
