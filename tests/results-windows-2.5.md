# Harmonia 2.5.0 trên Windows x64

Đã kiểm tra bản EXE bằng WebView2 trên Ryzen 7 7800X3D và GeForce RTX 5070. Dữ liệu âm thanh dùng cho các phép thử là các tệp tổng hợp cục bộ.

## Kết quả

| Phần | Kết quả quan sát |
| --- | --- |
| pytest | 120/120 bài đạt. Bao gồm các bài cũ và 28 ca mới về UVR, phối phổ, nhận diện thư mục, bộ nhớ đệm, thu âm mô phỏng, nhịp và MIDI. |
| EXE tự kiểm tra | Mở WebView2 và nền Acrylic. Basic Pitch chạy trên CPU và CUDA. Nhận đúng 96 BPM trên bài luyện tập. Hybrid Demucs trả bốn kênh. |
| Nhập tệp | Đọc âm thanh từ WAV, FLAC, OGG, MP3, M4A, MP4, MKV và WebM. Kiểm tra bằng tệp thử, khả năng đọc thực tế còn phụ thuộc codec và việc bảo vệ nội dung. |
| Cửa sổ thật | Đổi màu nền bên dưới và đo thay đổi màu qua hai phía của cửa sổ. Kéo đổi kích thước ở tám biên và góc. Kiểm tra tiếng Việt, tiếng Anh, ghim và thu gọn 530 × 190. |
| Timeline | Thử ba kiểu dạng sóng, tua, lặp, bám lưới, cuộn và thu phóng. Con trỏ cập nhật trung bình 59,58 lần mỗi giây trong lần đo khi phát với 8 stem. Đây là phép đo ngắn cho con trỏ, chưa đo toàn bộ khung hình trong mọi tác vụ. |
| Tách và xử lý | Thử CUDA với BS và Mel Roformer, Kim Inst V1 (E) và V2, SCNet, SCNet-XL, HTDemucs ft và 6s, DrumSep, EXP và một số model ONNX. Thử phối Min / Max, đầu ra FLAC, làm sạch một kênh và hàng loạt, A/B, hủy, mute, solo, cảm âm và mở lại từ cache. |
| Tách bộ trống | Chạy Kim Inst V2 → SCNet-XL và HTDemucs ft → DrumSep bằng CUDA trên bản phối tổng hợp 30 giây. Nhận đủ sáu kênh stereo đồng bộ, gồm kick, snare, toms, hi-hat, ride và crash. |
| Kho model | Dò được thư mục UVR6 đã đăng ký. Thử tái sử dụng trọng số và tải riêng UVR-DeNoise với tiến độ. Model ngoài danh mục hoặc khác mã kiểm tra có thể không tương thích. |
| MIDI | Thử ÷2, ×2, phách 1, máy đếm nhịp và âm lượng. Thử lưới, lọc theo giọng, loại nốt ngắn và đọc lại tệp MIDI. |
| FL Pack | Bản thử SCNet xuất 4 WAV stereo 44,1 kHz 24 bit, 6 MIDI và Chords.txt. Full Mix có track tempo cùng ba lớp nhạc. Đã kiểm tra cả 6 MIDI ở 96 BPM, 4/4, vị trí phách 1 đặt thử tại 1,25 giây. |

## Giới hạn

- Đã kiểm tra tệp trao đổi qua WinForms FileDrop (CF_HDROP). Chưa thử thao tác kéo thả vào một phiên FL Studio thật với bản này.
- Windows nhận thiết bị WASAPI loopback. Bài thử ghi tệp và hủy dùng đầu vào mô phỏng. Không thu tiếng đang phát hoặc mic cá nhân.
- Chỉ số đo phản ánh máy và tệp thử. Chất lượng tách, độ chính xác nốt và tốc độ thay đổi theo bản phối, model và phần cứng. Kênh im lặng có thể chứa rất ít tín hiệu. Trọng số [BS-Roformer Inst EXP](https://huggingface.co/pcunwa/BS-Roformer-Inst-EXP-Value-Residual) là lựa chọn thử nghiệm.
- EXE chưa ký số. Môi trường UVR, CUDA và các trọng số tách nhạc được cài riêng. Xem hướng dẫn ở README.md.

## Chạy lại

Từ thư mục mã nguồn có môi trường Python theo README, chạy `python -m pytest -q`. Dùng `Harmonia.exe --self-check` để thử EXE. Để chạy các bài giao diện, chọn một thư mục đích mới cho từng lần. Hai lệnh sau cần môi trường UVR và có thể tải thêm model.

```powershell
$env:STUDIO_PRODUCER="all"
.\Harmonia.exe --studio-check "$env:TEMP\Harmonia-producer-check"
Remove-Item Env:STUDIO_PRODUCER
$env:STUDIO_PLAYLIST="extended"
.\Harmonia.exe --studio-check "$env:TEMP\Harmonia-playlist-check"
Remove-Item Env:STUDIO_PLAYLIST
```
