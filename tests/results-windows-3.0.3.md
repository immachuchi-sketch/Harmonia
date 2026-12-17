# Harmonia 3.0.3 · Kiểm tra giao diện Windows x64

Ngày 17/12/2026. Đã chạy trực tiếp `Harmonia.exe` bản release với thư viện và hồ sơ WebView2 tách riêng. Dùng bài luyện tập để kiểm tra phát nhạc, chỉnh giao diện và tách bốn stem DSP.

## Nút kính và độ rõ

Đã kiểm tra 28 mẫu ở màn hình chính cùng ba nút trong Cài đặt. Alpha đo trên lớp vẽ của nút khi nghỉ, theo thang 0–255. Giá trị ở giữa nút không phải độ trong của toàn bộ cửa sổ.

| Nút | Giữa | Viền trên |
| --- | ---: | ---: |
| Lưu MIDI | 3 | 127 |
| Liên kết thư mục UVR | 3 | 121 |
| Đóng | 3 | 122 |
| Lưu | 3 | 122 |

Đã đóng, mở lại Cài đặt, chọn kiểu nền và lưu. Chữ trên các nút hành động màu trắng. Menu đang mở và nền hộp thoại vẫn có độ tương phản riêng. Đã mở các menu nguồn, chế độ phân tích, xuất tệp, FL Pack, lọc, máy đếm nhịp, lượng tử hóa và đồng bộ. Đã kiểm tra cả danh mục UVR và tab UVR6.

## Khoảng trống

- Kích thước 1480 × 930. Các nhóm trên thanh công cụ, hàng tab và thanh phát cao 48 px. Bốn sóng stem thẳng hàng với sóng chính, sai lệch 0 px.
- Mô phỏng WebView2 ở chiều rộng 1100 px, chiều cao 700, 756, 796 và 930 px. Đã đo vị trí nút trên từng hàng ở đầu và cuối danh sách. Không có hàng hiện một phần dưới thanh công cụ sau khi cuộn dừng. Ở 1100 × 700, hai hàng cuối cách thanh công cụ và đáy vùng cuộn lần lượt 10 và 9 px.
- Cuộn và rê chuột lên Liên kết thư mục UVR ở 1100 × 700. Viền của nút này, Đóng và Lưu vẫn hiện đủ.

[Ảnh Cài đặt](../docs/Settings.png) · [Cửa sổ nhỏ](../docs/SettingsCompact.png) · [Stem](../docs/Stems.png) · [Cuối danh sách](../docs/StemsCompact.png) · [Nền kính](../docs/Clear.png)

## Kiểm tra kỹ thuật

- TypeScript, Vite và Cargo release đã hoàn thành. 174 kiểm thử Python, 10 kiểm thử DSP và 2 kiểm thử Tauri đều đạt.
- Hai WebGL2 context dùng chung. Không ghi nhận mất context, lỗi khởi tạo hoặc canvas đục. Kiểm tra bằng `node frontend/desktop-check.mjs đường-dẫn-tới-Harmonia.exe`. Đặt `HARMONIA_Khi đảo nền đỏ và xanh sau cửa sổ, chênh lệch kênh đỏ trừ xanh đổi +270 và −267 ở hai phía trong chế độ Acrylic. Ở chế độ nền đặc, trung vị thay đổi bằng 0. Một lần đo bị cửa sổ khác che, đã chạy lại toàn bộ và đạt._PYTHON` tới Python có các phụ thuộc kiểm thử để đo nền Windows.
- BACKDROP
- Giữ nguyên mã xử lý audio và AI. Chưa chạy lại tách toàn bài bằng CUDA, thu mic hoặc nhập dự án trong FL Studio. Bản portable chưa ký số. Giữ thư mục `worker` cạnh `Harmonia.exe`.

