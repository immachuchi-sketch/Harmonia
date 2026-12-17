# Harmonia 2.6.0 · Grid / Sync

## Kiểm thử Windows x64

- Bộ pytest gồm 120 bài cũ và 18 bài mới. Cả 138 bài đều đạt. Các kiểm thử mới nằm trong `tests/test_sync.py`.
- Kiểm tra lưới qua 12.001 vị trí trong 600 giây và các điểm chuyển tempo ở 4/4, 3/4, 6/8. Tempo lần lượt là 127,985, 139,980 và 111,557 BPM. Sai lệch chuyển giây → phách → giây dưới 0,0000001 ms. Đây là độ chính xác của phép tính lưới.
- Mốc kéo ở phách 256 cho kết quả 139,987654 BPM với sai số dưới 0,0000000001 BPM. Di chuyển một mốc giữa bài giữ nguyên thời điểm của mốc tiếp theo.
- Nén và giải mã MP3 32 giây với phần im lặng đầu bài. Bộ dò tìm được 127,985 BPM và mốc phách đầu ở mẫu 14.407. Đỉnh sau giải mã nằm ở mẫu 14.408.
- Tín hiệu click khớp từng mẫu với vị trí dự kiến khi phát ở tốc độ 0,5×, 1×, 1,25× và 1,75×, kể cả khi cắt khối đúng đầu phách. Trường hợp 125 ms ở 44,1 kHz dùng cùng quy tắc làm tròn khi tua, phát click và cắt WAV.
- Dùng các khối PCM xác định trước để so sánh từng mẫu đầu ra khi nghe mix, solo, chuyển MIDI và lặp. Ở 1,275× và +3 bán âm, phần lẻ của bộ đếm mẫu được giữ qua mỗi vòng lặp.
- Kiểm tra cắt, thêm im lặng, tắt căn chỉnh, fade-in, MIDI loại 0 và loại 1, tick 0 và thời điểm chuyển tempo.

## Chạy ứng dụng

Trên Windows với WebView2, các bài kiểm tra dùng thư viện riêng và âm thanh thử nghiệm. Chạy `--studio-check` với biến `STUDIO_SYNC=device` để kiểm tra luồng âm thanh thật. Bộ thử đo tín hiệu sau khi trộn và đưa đầu ra về im lặng trước khi gửi tới thiết bị. Không thay đổi âm lượng Windows.

- Trong 4,2 giây có hai lần quay lại điểm lặp, con trỏ cập nhật **59,99 lần/giây**. Sai khác lớn nhất giữa hai con trỏ waveform và Piano roll dưới 0,002 px trên thước rộng 1.000 px. Thiết bị báo **0** lần thiếu dữ liệu trong **343** lượt gọi xử lý âm thanh.
- Đã thao tác đặt phách đầu, nudge, Shift + kéo, Alt + kéo, nhập số, lăn chuột, tap tempo, chuyển nhịp, tạo, kéo, xóa, hoàn tác và sửa mốc tempo. Thử click, nghe MIDI, lặp, đổi stem ở tốc độ 1,25× và +2 bán âm, lưu và mở lại bài. Hai sự kiện tempo ghi tại tick 0 và 15.360, lần lượt 487.518 và 500.517 micro giây trên nốt đen.
- Kiểm tra bố cục Việt và Anh, cửa sổ 940 × 650 và 1344 × 831, hai giao diện Studio Monochrome và Clear Liquid Glass. Thử cửa sổ thu nhỏ, chức năng ghim và hiển thị màu nốt.
- CPU và CUDA cùng chuyển bài mẫu thành 85 nốt Basic Pitch. Nhận dạng ba nốt ngâm nga tổng hợp. Mở được MP4, WebM, MKV, WAV, OGG, FLAC, MP3 và M4A. Demucs tạo bốn kênh. Kiểm tra HTDemucs CUDA trên mã nguồn với solo, âm lượng, xuất WAV, chuyển A/B, dọn âm và MIDI.
- Kiểm tra SCNet, FLAC 24 bit, tách và làm sạch stem, xuất FL Pack và mở lại bộ nhớ đệm. Bài thử dài 30 giây, đặt phách đầu tại 1,25 giây. Bốn WAV 24 bit đều dài 1.267.875 mẫu mỗi kênh ở 44,1 kHz. Sáu MIDI đều dài 28,75 giây, marker Beat 1 ở tick 0. Tệp Chords.txt bắt đầu từ 0,000 giây.

## Giới hạn

Các phép đo áp dụng cho máy và tệp thử. Chưa đo trễ âm học từ loa hoặc kiểm tra nhập trực tiếp bản 2.6.0 vào FL Studio. Thiết bị, tải CPU và xử lý đổi tốc độ có thể ảnh hưởng đến trễ và hình dạng đỉnh âm. Nhịp tự dò có thể sai với nhạc có lấy đà, thay đổi tốc độ hoặc thiếu tiếng trống rõ. MIDI dùng 960 tick trên nốt đen và tempo nguyên theo micro giây. Kiểm tra dự án DAW đã nhận bản đồ tempo khi nhập tệp. Bản EXE chưa ký số.
