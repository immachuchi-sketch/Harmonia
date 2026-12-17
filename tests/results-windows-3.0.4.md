# Harmonia 3.0.4 · Windows x64 · 18/12/2026

Bản dựng dùng Tauri release, WebView2, Vite và worker đóng gói bằng PyInstaller. Các bài chạy dùng thư viện thử riêng. Gói portable cần toàn bộ thư mục worker. UVR, UVR6 và môi trường CUDA là phần mở rộng cài riêng.

## Kết quả

| Hạng mục | Quan sát |
| --- | --- |
| Python | 185 bài đạt, gồm phục hồi cache, hủy tác vụ, lỗi tải model, khởi động và định tuyến khi thiếu VRAM |
| Rust | 10 bài DSP và 2 bài giao tiếp worker đạt với Cargo release và lockfile |
| Frontend | TypeScript và Vite thành công. Dùng Playwright kết nối WebView2 của EXE để kiểm tra giao diện |
| Nhập và mở lại | MP3, WAV, FLAC, M4A, MP4, MKV, WebM, OGG. Worker nhận lệnh thả tệp. Mở từ cache mất 62–65 ms trong lần đo, có tính thời gian chờ lấy kết quả |
| Thu | Mở mic và WASAPI loopback thật trong thời gian ngắn. Mẫu giọng tổng hợp xuất 8 nốt MIDI. Thử hủy và mở lại |
| Đồng bộ | 441 callback, 0 lần thiếu dữ liệu đầu ra, 2 vòng lặp. Kiểm tra tap, thay đổi BPM, đặt phách đầu, kéo hai mốc và hai sự kiện tempo trong MIDI |
| MIDI | Kiểm tra bản phối, giai điệu, hợp âm, lượng tử hóa, độ dài tối thiểu, khóa âm giai, chỉnh hợp âm, xuất theo ô đầu và dữ liệu kéo CF_HDROP |
| FL Pack | Không có stem xuất 2 MIDI và Chords.txt. Với 4 stem xuất 4 WAV, 6 MIDI và Chords.txt. Đọc lại các tệp MIDI để kiểm tra tempo và số chỉ nhịp |
| CUDA | Chạy riêng BS-Roformer, SCNet, SCNet-XL, HTDemucs và DrumSep trên mẫu ngắn. Basic Pitch xuất MIDI cho bốn stem |
| CPU và UVR | Phát hiện 18 model liên kết. Thử ensemble SCNet + HTDemucs và chuỗi BS-Roformer → Kim V2 → HTDemucs. Auto có thể dùng CPU khi VRAM trống dưới 2 GiB cho BS, Mel và Kim. Chọn CUDA thủ công giữ nguyên đường xử lý |
| UVR6 | Thử hủy, chạy ensemble, trộn lại 1.323.000 khung và mở lại từ cache. Sai lệch tuyệt đối tối đa khi cộng stem là 5,96 × 10⁻⁸ |
| Stem | Thử bài 30 giây, solo, gain, A/B khi phát, khôi phục WAV trùng mẫu gốc, cảm âm, làm sạch hàng loạt. Kiểm thử bật chuẩn hóa đỉnh riêng khi cần đo −1 dBTP |
| Vòng đời | Thử hủy cây tiến trình và kết thúc đột ngột phiên EXE thử nghiệm trên Windows. Không còn tiến trình con trong phiên đo |

## Kiểm tra giao diện

Kiểm tra Liquid Glass và Solid Dark, piano roll, hợp âm, stem, UVR, UVR6, Cài đặt, chuyển VI/EN, ghim và thu gọn. Đối chiếu vị trí sóng stem, vùng vẽ của nút kính và nhãn hợp âm hẹp. Kiểm tra khung, phóng to, thu nhỏ, khôi phục, đóng và vùng kéo đổi kích thước trong bộ thử Windows.

Ba chế độ Off, Color map và Multiband đều vượt 60 callback/giây trong các cửa sổ đo khoảng 1,6 giây trên máy thử. Tần suất callback phụ thuộc màn hình và khác số khung hình trình bày thực tế. Đã kiểm tra đổi màu nền phía sau cửa sổ bằng DWM. Trong lượt kiểm tra EXE không ghi nhận lỗi console, lỗi trang hay mất ngữ cảnh WebGL.

## Chạy lại

Dùng môi trường Windows đã cài phụ thuộc theo README. Các bài kiểm thử GPU và UVR cần runtime cùng trọng số tương ứng. Kiểm tra desktop cần WebView2 và thư mục giao diện đã cài npm.

```powershell
python -m pytest -q
cargo test --locked --release --manifest-path native/Cargo.toml --lib
cargo test --locked --release --manifest-path src-tauri/Cargo.toml
npm --prefix frontend run check
$env:HARMONIA_BACKDROP_PYTHON = (Get-Command python).Source
node frontend/desktop-check.mjs .\Harmonia-3.0.4\Harmonia.exe
```

## Giới hạn

EXE chưa ký số. Chưa xác nhận thao tác kéo thả vào FL Studio đang chạy, thao tác Windows Snap bằng chuột, mọi bản dịch ở mọi nhánh lỗi hoặc phiên phát liên tục nhiều giờ trên các cấu hình khác. Bộ thử dùng cả EXE Tauri và các kịch bản WebView2 gọi cùng dịch vụ xử lý nhạc. Kết quả đo áp dụng cho máy và dữ liệu thử.
