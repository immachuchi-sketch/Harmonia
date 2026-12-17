# Harmonia · Kính trên Windows

Âm thanh và thời gian là lớp nội dung chính. Cửa sổ nhận màu thật từ ứng dụng nằm phía sau qua DWM. Không có ảnh nền, bản sao màn hình hoặc lớp chuyển màu giả lập hình nền trong ứng dụng.

| Thành phần | Quy ước |
| --- | --- |
| Cửa sổ | WebView2 trong suốt, DWM blur-behind, lớp phủ xanh than 34% hoặc khói tối, viền bo của hệ thống |
| Bố cục | Khe 12 px, thu còn 10 px ở cửa sổ thấp. Bo góc 20–26 px. Dock chạy hết chiều ngang |
| Tấm kính | Trắng 7–12%, mờ 24 px và bão hòa 180%, viền chéo 1 px bắt sáng ở góc trên trái, bóng mềm |
| Dữ liệu | Lót tối cục bộ trên sóng âm, lưới và bàn phím. Hợp âm tím, bass ngọc bích, giai điệu vàng mơ. Xanh băng cho con trỏ, vùng chọn, phát và lưu MIDI |
| Chữ | Segoe UI Variable, số có chiều rộng cố định. Tên bài 21–22 px, nhãn 12–14 px, tên hợp âm 30–36 px |
| Tương tác | Kéo vùng trống đầu bài và thương hiệu, bấm đúp để phóng to hoặc khôi phục. Tab có thấu kính trượt, chuyển động ngắn, tôn trọng giảm chuyển động |
| Khả năng đọc | Tăng độ tối khi chọn kính khói. Dùng nền đặc nếu hệ thống tắt trong suốt. Độ mờ không chạy theo nhịp |

Tách lớp vẽ nốt khỏi con trỏ. Giữ dòng thời gian và vị trí tua đồng bộ khi thay đổi độ rộng cửa sổ, ngôn ngữ, âm sắc và chế độ hiển thị.
