# Harmonia 2.5.1 · Kiểm tra giao diện Windows

Bản này chỉnh cách vẽ, bố cục và vật liệu của cửa sổ. Giữ nguyên bộ phân tích âm thanh, UVR, mô hình tách stem, MIDI, cơ chế phát, bộ nhớ đệm và các bộ xử lý CPU/CUDA.

## Kết quả kiểm tra trên EXE

- Studio đơn sắc mặc định dùng nền #09090B và bề mặt #111114. Cả hai màu đã được đối chiếu bằng WebView2. Hồ sơ cũ có tùy chọn hợp lệ sẽ được giữ nguyên.
- Liquid Glass trong suốt dùng nền tối 35% trên Acrylic. Đã chụp hai chế độ từ cửa sổ thật trên Windows, kiểm tra với nền sáng và nền nhiều màu. Đổi nền thử bên dưới làm thay đổi giá trị đỏ trừ xanh dương trung vị ở hai phía lần lượt +64 và −64. Hiệu ứng vẫn phụ thuộc thiết lập trong suốt của Windows.
- Thử ở 1344 × 831, 1130 × 720 và 940 × 650. WebView2 báo tỉ lệ điểm ảnh 1×. Không phát hiện tràn hoặc chồng lên nhau ở các vùng được đo. Chiều cao ba nút nhập là 38 px, thanh công cụ timeline 27 px và thanh phát 56–60 px. Kiểm tra tiếng Việt, tiếng Anh và cửa sổ thu gọn 530 × 190.
- Mẫu dày 39 đoạn gồm Ebmadd9, Fm7, Bbm7b5 và F#maj7. Đo chiều rộng thực của nhãn trên canvas, kiểm tra khoảng trống giữa nhãn, xem chi tiết khi rê chuột và kiểm tra tên đầy đủ khi phóng 4 lần. Vạch phát dừng phía trên làn nhãn.
- Đã kiểm tra lớp ghi sáng nốt khi phát và đo được 145 lần cập nhật con trỏ trong khoảng 2,4 giây trên máy thử. Chỉ số này không đại diện cho mọi cấu hình hoặc số khung hình của toàn cửa sổ.
- EXE tự kiểm tra đạt với 8 định dạng, 85 nốt Basic Pitch trên cả CPU và CUDA và bốn đầu ra Demucs. Chạy thử quy trình UVR SCNet trên CUDA, solo/mute, xuất FLAC 24 bit, FL Pack, MIDI, mở lại từ cache và ghim cửa sổ.
- 120/120 bài pytest đạt. Các bài WebView2 riêng kiểm tra ba kiểu dạng sóng, điều khiển phát, thanh trượt, đổi chế độ, đổi kích thước, ghi âm mô phỏng, cảm âm và xuất tệp. Không thu âm cá nhân. Bản thử không điều khiển FL Studio.

## Chạy lại

Chạy `python -m pytest -q` từ bộ mã nguồn đã cài phụ thuộc. Với bản EXE, chạy `Harmonia.exe --self-check` để kiểm tra môi trường. Trên desktop Windows mở khóa, có thể dùng PowerShell để chạy từng lượt kiểm tra giao diện. Mỗi lượt dùng một thư mục mới.

```powershell
foreach ($mode in 'layout','native') {
    $env:STUDIO_POLISH = $mode
    $target = Join-Path $env:TEMP ("Harmonia-" + [guid]::NewGuid())
    Start-Process .\Harmonia.exe -ArgumentList @('--studio-check', ('"' + $target + '"')) -Wait
    Get-Content (Join-Path $target 'ui.txt')
}
Remove-Item Env:STUDIO_POLISH
```

Bài native cần hiệu ứng trong suốt của Windows và một vùng màn hình không bị che. Các bản chụp dùng nền thử do bài kiểm tra tạo ra.
