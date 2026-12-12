# Harmonia 2.1 · Kiểm tra Windows

Ngày 13/12/2026, Windows 11 x64 build 26300, WebView2 và hiệu ứng trong suốt của hệ thống đang bật. Các phép thử dùng thư viện tạm. Ảnh xem trước lấy từ cửa sổ thật đặt trước một cửa sổ màu dùng riêng cho thử nghiệm. Ứng dụng không chứa ảnh nền này.

| Phép thử | Kết quả |
| --- | --- |
| pytest | 59 kiểm thử đạt |
| tests.ui_frame | Đổi Việt và Anh, xem thử sắc kính, lưu, mở lại và hủy thay đổi. Thu nhỏ, khôi phục, phóng to theo vùng làm việc và đóng bằng các nút trên cửa sổ. Kiểm tra kích thước tối thiểu 940 × 650 |
| tests.ui_smoke | Dòng thời gian, chọn và sửa hợp âm, vòng lặp A–B, chuyển tông, tempo, nhạc cụ, tách stem, hoàn tác, 6 định dạng xuất và mở tệp. Ở 955 × 670, các ô nhịp và phần gợi ý Guitar vừa chiều cao |
| tests.ui_midi | Bản phối SMF 1 với 68 nốt, MIDI đa âm SMF 0 với 85 nốt, giai điệu 14 nốt, mic mô phỏng 8 nốt. Kiểm tra bản MIDI đã ghi bằng mido |
| tests.ui_native | Nền đổi màu truyền qua cửa sổ, chuyển sắc bị làm mờ, kiểm tra cả nền trắng, sắc trong suốt và kính khói. 669 lần cập nhật vị trí trong khoảng 2,4 giây khi phát qua đầu ra mô phỏng. Đây là số lần cập nhật ở WebView2, không đo số khung hình hiển thị vật lý |
| Harmonia.exe --self-check | CPU và CUDA nhận 96 BPM và 85 nốt trên bài mẫu. Kiểm tra Demucs 4 stem, MIDI, WebView2, vật liệu Acrylic và 8 vùng đổi kích thước |
| Cửa sổ EXE 1360 × 870 | Không có WS_CAPTION, có WS_THICKFRAME. Đảo hai mảng đỏ và xanh sau cửa sổ làm trung vị chênh lệch R−B thay đổi +80 bên trái và −81 bên phải. Giá trị dọc cạnh màu chuyển dần qua vùng giữa. Tiến trình thoát với mã 0 |

Chưa kiểm tra trên Windows 10, chưa thử thao tác kéo thả vào Snap bằng chuột thật hoặc thu bằng mic vật lý trong đợt này. Kết quả MIDI tùy bản nhạc và chất lượng thu âm.
