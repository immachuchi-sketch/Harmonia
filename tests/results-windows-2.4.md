# Harmonia 2.4.0 · Kiểm tra Windows x64

Ngày 14 tháng 12 năm 2026. Máy thử dùng AMD Ryzen 7 7800X3D, RAM 31,2 GiB, GeForce RTX 5070, WebView2 và Windows Acrylic. Mỗi bài thử tự tạo một thư viện riêng. Tệp mẫu **Mưa qua hiên** do Harmonia tổng hợp dài 30 giây, 96 BPM, 4/4. Các phép đo dưới đây mô tả máy và tệp thử này.

## Playlist và stem

| Chế độ HTDemucs v4 | Thiết bị | Hàng hiện | Cập nhật con trỏ mỗi giây | Nốt MIDI bass sau xử lý |
| --- | --- | ---: | ---: | ---: |
| Nhanh | CPU | 4 | 59,96 | 13 |
| Tiêu chuẩn | CUDA | 6 | 59,58 | 12 |
| Mở rộng | CUDA | 9 | 59,55 | 12 |

Khi thử chế độ Nhanh, đặt `CUDA_VISIBLE_DEVICES=-1` riêng cho tiến trình thử để kiểm tra tự chọn CPU. Bộ kiểm thử chạy bản EXE qua WebView2, đếm thay đổi vị trí con trỏ trong khoảng 2,4 giây bằng requestAnimationFrame. Phép đo không bao gồm tốc độ suy luận AI và không đại diện cho mọi máy. Thiết bị phát giả lập giữ thời gian chạy mà không phát âm ra loa. Dùng sự kiện chuột tổng hợp trong WebView2 cho các thao tác kéo và cuộn.

- Đổi hai loại thước, kiểm tra 6/8, mốc đầu ô, bám lưới, tua, vùng lặp hai chiều, xóa vùng, hai kiểu kéo ngang, mép thanh điều hướng, thu phóng theo chuột và tự cuộn. Kiểm tra khung nhìn khi dừng. Mép đầu và độ rộng vùng sóng chính so với các hàng stem sai lệch dưới 1,1 px CSS.
- Hủy một lần tách rồi khởi động lại. Kiểm tra Solo, mức 74%, ghi WAV, nghe A/B khi đang phát, cảm âm bản sạch, đọc tệp MIDI đối chiếu với Piano roll, xử lý đồng loạt và giữ nguyên thiết lập nghe riêng cùng mức âm lượng. Sau khi thoát, kiểm tra thư mục phiên không còn tệp PCM .raw.
- Mở rộng chạy đủ HTDemucs 6s, Mel-Band Karaoke, MDX23C DrumSep và Mega 53. Chín hàng vượt ngưỡng là bè, bass, trống, bộ gõ, guitar, phím đàn, dây, synth và phần khác. Số kênh được quyết định bằng ngưỡng tín hiệu. Việc có kênh không chứng minh nhạc cụ thật sự có trong bài. Một phần âm từ nhạc cụ khác có thể lọt vào.
- Bass ở chế độ Mở rộng dùng khử vang và lọc nhiễu UVR kèm DSP. Chế độ Nhanh và Tiêu chuẩn dùng DSP. WAV stereo float 32 bit chứa đúng 1.323.000 khung ở 44.100 Hz. Mức đỉnh sau xử lý đạt −1 dBTP trong sai số 0,02 dB khi đo nội suy 4×. Chuyển về **Gốc** cho kết quả trùng từng mẫu với bản xuất trước khi xử lý.

## Mô hình và hồi quy

- 92 kiểm thử pytest đạt. Có kiểm thử ngoại tuyến cho 18 tổ hợp chế độ và model chính, kênh im lặng, khôi phục kênh cha khi thiếu model phụ, tín hiệu chồng lấn, khối ngắn, chuyển CUDA sang CPU khi giả lập thiếu VRAM, hủy, chuỗi làm sạch, đỉnh thực, bộ trộn 12 kênh và giải phóng tệp tạm.
- Đã chạy riêng bộ xử lý trên PCM thật với HTDemucs 6s và SCNet ở cả CPU và CUDA. Đã chạy trên CUDA với BS-Roformer, Mel-Band Roformer, MDX23C, MDX-Net ONNX, Karaoke, DrumSep, Mega 53, DeEcho-DeReverb, DeNoise Lite và Bleed Suppressor. Mỗi lần kiểm tra có tệp kết quả và đúng nhóm đầu ra. Chưa đo độ tách nguồn trên bộ nhạc có stem tham chiếu.
- EXE tự kiểm tra Basic Pitch CPU và CUDA cùng nhận 96 BPM, cùng chuỗi 12 hợp âm và 85 nốt. Giọng mô phỏng cho nốt 60, 64 và 67. Hybrid Demucs cho bốn kênh. WebView2 nhận cửa sổ Acrylic và đủ tám vùng đổi kích thước.
- Các bài kiểm thử UI cũ đạt với ba kiểu sóng, hai ngôn ngữ, hai chế độ kính, điều khiển phát, thu giọng mô phỏng, lưu và đọc lại MIDI, sửa hợp âm, hoàn tác và sáu định dạng xuất. Đã kiểm tra cửa sổ 940 × 650 và phóng to. Thử kính trên nền kiểm soát riêng ở góc phải dưới để tránh cửa sổ khác che ảnh. Khi đảo nền đỏ và xanh, chênh lệch hai nửa là +151 và −152.
- Giải mã WAV, FLAC, MP3, OGG và M4A đạt. Phép đo GuitarSet 30 bản thu, 946,1 giây, cho 73,04% đúng nốt gốc và 64,43% đúng nhóm chất hợp âm như trước. Các số này dùng cho nhận diện hợp âm.
- Phiên bản này chưa thử loa, mic vật lý hoặc nhập trực tiếp vào FL Studio. Bài thử thay hộp thoại lưu bằng đường dẫn kiểm soát và đọc tệp MIDI bằng Mido.

## Cách chạy lại

Dùng môi trường nguồn đã cài theo README. Bài thử giao diện cần phiên Windows đang mở khóa và thư mục mới. Các bài UVR dùng thư mục model cục bộ. Khi bộ xử lý chưa có trọng số, cần mạng để tải.

```powershell
$py = "$env:LOCALAPPDATA\Harmonia\dev\Scripts\python.exe"
& $py -m pytest -q
& .\Harmonia.exe --self-check
$env:HARMONIA_UVR = "$env:LOCALAPPDATA\Harmonia\uvr"
$env:HARMONIA_MODELS = "$env:LOCALAPPDATA\Harmonia\models"
foreach ($mode in "quick","standard","extended") {
    $env:STUDIO_PLAYLIST = $mode
    $dest = Join-Path $env:TEMP ("Harmonia-" + $mode + "-" + [guid]::NewGuid())
    $test = Start-Process -FilePath .\Harmonia.exe -ArgumentList '--studio-check',('"' + $dest + '"') -Wait -PassThru
    Get-Content -LiteralPath (Join-Path $dest 'ui.txt') -Encoding utf8
    if ($test.ExitCode) {throw "Test failed ($mode)"}
}
Remove-Item Env:STUDIO_PLAYLIST
```
