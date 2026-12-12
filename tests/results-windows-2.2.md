# Harmonia 2.2.0 · Kiểm tra Windows

Ngày 13/12/2026 trên Windows 11 x64 và WebView2. Các bài thử dùng thư viện riêng và bài mẫu Mưa qua hiên. Ảnh giao diện được chụp trên cửa sổ thật với một nền màu kiểm thử nằm sau ứng dụng.

| Phép thử | Kết quả |
| --- | --- |
| pytest | Cả 59 kiểm thử đều đạt trên cây mã nguồn đóng gói |
| tests.ui_native | Windows trả đúng mã cho cả bốn cạnh và bốn góc. Đảo hai nửa nền đỏ và xanh khiến chênh lệch R−B trung vị thay đổi +60 bên trái và −60 bên phải. Vùng chuyển màu được làm mờ. Đã thử cả nền trắng, Kính trong và Kính khói |
| Phát qua đầu ra mô phỏng | Hai lượt đo ghi nhận 144 và 145 vị trí con trỏ trong khoảng 2,4 giây. Đo cập nhật của WebView2, không đo số khung hình xuất ra màn hình |
| tests.ui_optics | Lưới trắng đen đảo sắc độ tại 26,26% điểm mẫu ở hai đầu cong, 0% ở giữa. Thanh tua mở từ 7,6 × 28,56 lên 40 × 34 px rồi trở lại. Đã kiểm tra chuyển tab, đổi nhạc cụ, phản chiếu theo con trỏ, âm lượng, tốc độ, cao độ, dịch tông và hủy bằng Escape |
| tests.ui_frame | Thanh tiêu đề 38 px, cả hai ngôn ngữ, xem trước và lưu sắc kính, phóng to theo vùng làm việc, thu nhỏ, khôi phục và đóng. Bố cục ở 940 × 650 vừa cửa sổ |
| tests.ui_smoke | Đọc tệp, tua và lặp đoạn, chỉnh hợp âm, hoàn tác, đổi nhạc cụ, xem Guitar ở 955 × 670, tách stem và xuất sáu định dạng |
| tests.ui_midi | Đọc lại MIDI bằng mido. Bản phối SMF 1 có 68 nốt, bản đa âm SMF 0 có 85 nốt, giai điệu 14 nốt, mic mô phỏng 8 nốt |

Windows xử lý nền bên ngoài. Phép đo khúc xạ kiểm tra nội dung bên trong WebView2. Chưa thử mic vật lý hay Windows 10 trong đợt kiểm tra này.
