# Harmonia 2.7.0 · Hiệu năng trên Windows x64

Ngày 15/12/2026 · Ryzen 7 7800X3D, 16 luồng · RAM 31,2 GiB · RTX 5070, 12.227 MiB · WebView2 · CPython 3.12.16 · Rust MSVC x64

**Cách chạy**

Giải nén cả thư mục rồi mở `Harmonia.exe`. Giữ `_internal` và `models` cạnh EXE. Bản này chưa ký số. Không cần cài Rust để dùng bản Windows.

## Kết quả đo

| Phép đo | 2.6.0 | 2.7.0 |
|---|---:|---:|
| Mở EXE đến khi giao diện sẵn sàng, trung vị 3 lần | 3.295 ms | 1.047 ms |
| RAM riêng khi chờ, gồm WebView2 | 437,1 MiB | 355,5 MiB |
| RAM riêng sau Basic Pitch và SCNet CUDA | 558,1 MiB | 490,2 MiB |
| Bộ nhớ thường trú của tiến trình chính trước / sau | 203,6 / 223,8 MiB | 130,9 / 154,2 MiB |
| VRAM riêng của tiến trình chính trước / sau | 0 / 0 MiB | 0 / 0 MiB |
| VRAM gồm WebView2 trước / sau | 103,7 / 112,6 MiB | 105,5 / 114,9 MiB |
| Giải mã WAV stereo 4 phút 30 giây | 113,225 ms | 87,506 ms |
| Tạo sóng Off | 49,028 ms | 11,150 ms |
| Tạo sóng Color map | 409,121 ms | 24,694 ms |
| Tạo sóng Multiband | 588,538 ms | 25,072 ms |
| Dịch vùng 6 giây, Off / Color map / Multiband | 2,087 / 29,066 / 13,317 ms | 0,386 / 0,408 / 0,467 ms |
| Con trỏ khi phát | 60,24 lần/s | 59,99 lần/s |
| CPU khi phát | 3,11% | 3,11% |
| CPU khi kéo và zoom theo lịch tối thiểu 16 ms | 4,27% | 4,29% |
| Số lần vẽ lại khi gửi 120 thay đổi vùng xem mỗi giây | 119,98 lần/s | 119,98 lần/s |
| CPU với tải 120 thay đổi mỗi giây | 6,65% | 5,42% |
| Dung lượng EXE | 101,88 MiB | 10,89 MiB |
| ZIP phát hành | 128,94 MiB | 103,42 MiB |

**Khởi động.** Tính từ khi yêu cầu mở tiến trình đến lần ghi cài đặt sau khi WebView2 đã tải thư viện, gắn điều khiển và hiển thị giao diện. Mỗi lần chạy dùng thư mục dữ liệu mới, không xóa cache hệ điều hành. Thời gian lần lượt là 3.008, 3.295, 4.079 ms ở 2.6 và 3.677, 1.047, 963 ms ở 2.7. Trung vị giảm 68,2%. Mục tiêu dưới một giây chưa đạt ổn định. Phân tích bài đầu diễn ra sau mốc đo.

**Sóng và giao diện.** Dùng cùng WAV 270 giây, 44,1 kHz, stereo 16 bit, 1.600 cột, chạy Off rồi Color map và Multiband trên cùng dự án. Mỗi kiểu sóng được tạo lần đầu, hai kiểu sau dùng lại biên độ đã có. Tốc độ tăng tương ứng 4,4×, 16,6× và 23,5×. Số đo khi kéo là trung vị 50 vùng mới sau khi tạo tháp dữ liệu, chưa gồm truyền sang JS và vẽ lên màn hình. Thử 120 Hz đếm số lần hoàn thành hàm vẽ trong WebView2 trong sáu giây. Tốc độ khung hình thực tế còn phụ thuộc màn hình, trình điều khiển và ứng dụng khác.

**CPU, RAM và GPU.** Các phép đo so sánh dùng ứng dụng chạy từ mã nguồn với cùng bộ đo, thư viện riêng và bài mẫu 30 giây. CPU là tổng thời gian CPU của cây tiến trình chia cho thời gian thực và 16 luồng. RAM riêng dùng Private Bytes. VRAM lấy từ bộ đếm Dedicated Usage theo PID của Windows. Cả hai bản đều dừng worker AI sau tác vụ. GPU của WebView2 vẫn giữ bề mặt vẽ. Không có bằng chứng giảm VRAM tổng. Mức sử dụng CPU khi phát gần như giữ nguyên. Chênh lệch nhỏ có thể do tải nền. Mỗi trường hợp dùng một lượt đo, ngoài các số trung vị đã ghi rõ.

**Phân phối.** Bản 2.6 dùng EXE tự giải nén. Bản 2.7 dùng thư mục portable 273,09 MiB sau giải nén, gồm EXE và runtime, thư viện Rust, giấy phép và trọng số Basic Pitch rời. ZIP 2.6 kèm mã nguồn và FL Pack mẫu. Bản 2.7 cung cấp hai gói này riêng, vì vậy mức chênh ZIP không phản ánh riêng tối ưu mã. Kiểm tra từng byte của 557 tệp trong ZIP phát hành với thư mục đã chạy.

## Phần đã chuyển sang Rust

- `harmonia_core.pyd` dùng PyO3. Trình phát dùng cpal/WASAPI, hàng đợi rtrb, đồng hồ mẫu nguyên tử và một callback đầu ra chung. Trộn stem, phát nốt MIDI, click, đổi tốc độ và cao độ được chuẩn bị ngoài callback. Bộ kéo giãn Signalsmith dùng mã C++ qua Rust. Có đường dự phòng PortAudio cho thiết bị không tương thích.
- Symphonia giải mã, realfft và Rayon tính phổ, Rust xử lý đỉnh, RMS, ba kiểu sóng, các phép đổi nhịp và thời gian, dò điểm chuyển, lọc nốt và ghi WAV căn ô 1. Dữ liệu PCM ánh xạ tệp. Cache sóng dùng LZ4 và CRC, dựng các mức chi tiết từ lớp cơ sở. Thư viện SQLite và siêu dữ liệu dùng zlib.
- Trong Cài đặt, hạn mức 512 MiB đến 16 GiB áp dụng cho PCM trộn và sóng có thể tái tạo. Mặc định 4 GiB. Dọn theo dự án lâu chưa mở, bảo vệ bài đang dùng, stem đã lưu, model, mốc nhịp và chỉnh sửa. Dung lượng thực có thể vượt hạn mức khi bài đang mở lớn.
- Python điều phối worker, nhận diện hợp âm, một phần DSP ngoại tuyến, nhận dạng giọng và ghi MIDI. Các model PyTorch tiếp tục dùng môi trường riêng. SCNet ONNX dùng STFT của Rust và ONNX Runtime khi có thư viện tương thích. WebView2 dựng các lớp vẽ tĩnh, con trỏ và phần nốt đang phát riêng. Danh sách bài và mixer dài dựng theo vùng xem.

## Kiểm thử

- `cargo test --locked --release` đạt 9/9. Bao gồm đổi tần số lấy mẫu với vòng lặp ở 1,275× và +3 bán âm, click 44,1 và 48 kHz, thời điểm onset, chống lỗi lệch pha và hàng đợi thu. Pytest đạt 145/145 gồm 138 bài cũ. Chế độ dự phòng đạt 141 bài, bỏ qua 4 bài riêng cho Rust.
- EXE bàn giao đạt cả 8 lượt tự kiểm tra và giao diện. Đã xác nhận nạp Rust, CPU/CUDA đều trích 85 nốt, mở MP4, WebM, MKV, WAV, OGG, FLAC, MP3 và M4A. Đã thử DSP, Demucs, tách SCNet, HTDemucs, hủy tác vụ, chuyển A/B, solo, mute, volume, xuất WAV, FLAC 24 bit, MIDI, FL Pack, dữ liệu kéo tệp CF_HDROP và mở lại dự án.
- Khi dùng thiết bị WASAPI thật, bộ thử đưa tín hiệu về im lặng sau khi trộn. Có 438 lượt gọi, 0 lần thiếu dữ liệu, hai vòng lặp và 59,99 lần cập nhật con trỏ mỗi giây. Hai con trỏ lệch dưới 0,001 px khi quy về thước rộng 1.000 px. Kiểm tra thay tempo MIDI ở tick 0 và 15.360. Đây là phép đo trong bài thử cụ thể.
- Kiểm tra Clear Liquid Glass trên nền kiểm thử riêng, Studio Monochrome, chế độ nhỏ, bố cục Anh và Việt, thao tác khung cửa sổ và 8 cạnh thu phóng. Thử 5.000 bài và 30 hàng stem mô phỏng. Bài thử mic 48 kHz giả lập giữ đủ 8 nốt kể cả nốt lấy đà.
- Tác vụ CUDA riêng trên đoạn tổng hợp bốn giây trả ra 2 stem BS-Roformer, 4 SCNet-XL, 6 DrumSep và 4 SCNet ONNX. FL Pack mẫu có bốn WAV 24 bit dài 1.267.875 mẫu mỗi kênh, sáu MIDI dài 28,75 giây và Chords.txt.
- GuitarSet gồm 30 bản thu với tổng thời lượng 950,67 giây. Tỷ lệ đúng âm gốc 78,3% và đúng loại hợp âm 75,3% theo bộ đo của dự án.
- Chưa thử DirectML trên phần cứng riêng, thu thực tế từ mic hoặc âm thanh hệ thống, đo trễ từ loa hoặc thả trực tiếp vào FL Studio. Đã kiểm tra sự hiện diện của đầu vào loopback và hàng đợi thu tổng hợp. Không thể bảo đảm mọi thiết bị đều không có tiếng nổ hoặc mất mẫu.

## Tái lập

Dùng `install.ps1 -Build` trong mã nguồn để dựng thư mục ứng dụng. Để chạy bộ đo, xem README và `tests/performance.py`. Tham số `waves` đo sóng, `stress` đo vẽ lại ở 120 Hz. Chạy không có tham số chế độ để đo RAM, CPU và GPU với các worker CUDA đã cài. Dữ liệu chi tiết nằm trong `tests/performance-windows-2.7.json`.
