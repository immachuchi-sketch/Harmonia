# Harmonia 3.0.0 trên Windows x64

## Phạm vi

Bản portable dùng Tauri 2 và WebView2. Thử bằng thư viện tạm với bài **Mưa qua hiên** để giữ nguyên thư viện cá nhân. Đối chiếu đủ 40 tệp trong `frontend/src/components/liquid-glass` với [mã nguồn Liquid Glass UI](https://github.com/bilalgursen/liquid-glass/tree/eb79ea775ff7f099145a2731c4468dc756337fbf/src/components/liquid-glass). Nội dung từng byte trùng khớp.

| Kiểm tra | Kết quả |
| --- | --- |
| Python, `pytest -q` | 174/174 đạt |
| Rust DSP, `cargo test --release --locked --lib` | 10/10 đạt |
| Tauri, `cargo test --release --locked` | 2/2 đạt |
| TypeScript, Vite và biên dịch EXE release | Đạt |
| Mở bản đóng gói trong hồ sơ mới | WebGL2 hoạt động, 29 phần tử có `data-glass-ready` |
| Cửa sổ 1480 × 930 | Sáu cụm đo ở thanh timeline, tab và thanh phát đều cao 48 px. Các bảng và điều khiển được đo nằm trong cửa sổ |
| Phát bài mẫu, tắt tiếng trong app | WebView2 ghi trung bình 59,8 sự kiện DrawFrame/giây trong khoảng 5 giây. Phân vị 95 của khoảng cách giữa hai lần requestAnimationFrame là 17,2 ms |
| Tách nhanh bằng DSP | Bốn stem. Vị trí bên trái mỗi sóng lệch 0 px so với sóng chính |
| Chuyển chế độ kính trong Cài đặt | Windows trả về `acrylic`. Ảnh chụp từ WebView2 không chứa nền desktop thật |
| UVR6 | Đọc được bản cài 6.0.1 và danh sách 18 model trên máy thử |

### Thử tương tác

Đã thử kéo thanh tua, chỉnh tốc độ và cao độ, chọn lưới bằng chuột và bàn phím, đổi ngôn ngữ, chuyển máy phát thu gọn, chọn model UVR6, bật màu theo lớp nhạc, mở các menu xuất và điều chỉnh từng stem. Đã kiểm tra MIDI được tạo để kéo ra ứng dụng khác. Các chế độ sóng trả về dữ liệu trong bài thử worker.

### Chạy lại

Dựng theo [hướng dẫn Windows](../src-tauri/README.md). Từ thư mục dự án, chạy `node frontend/desktop-check.mjs "đường-dẫn-tới-Harmonia.exe"`. Bài thử ghi ảnh vào thư mục tạm được in ở đầu kết quả. Có thể xem [giao diện chính](../docs/Harmonia.png), [stem](../docs/Stems.png), [UVR6](../docs/UVR6.png) và [Clear](../docs/Clear.png).

### Giới hạn

Kết quả DrawFrame đo tốc độ vẽ trong WebView2 trên máy thử. Tốc độ khi cùng chạy DAW, giải mã GPU hoặc xử lý bài dài có thể thay đổi. Chưa chạy tách trọn bài bằng UVR6 trên CUDA, thu âm thực từ mic hoặc WASAPI, hay thả tệp trực tiếp vào FL Studio trong lượt kiểm tra này. Các phép thử phụ thuộc bộ dữ liệu GuitarSet riêng, toàn bộ trọng số tùy chọn và giao diện pywebview cũ không thuộc lần chạy này. EXE chưa ký số.

