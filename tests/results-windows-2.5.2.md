# Harmonia 2.5.2 · Màu nốt và FL Pack

- Bản phối hiển thị hợp âm màu vàng, bass màu đỏ san hô và giai điệu màu xanh da trời. Màu tương ứng với vai trò nốt, kể cả khi hai lớp có cùng cao độ. Phần giao nhau có thể che khuất nhau. Bấm tên một lớp để ẩn hoặc hiện.
- WebView2 kiểm tra màu các nút chú giải và điểm ảnh trên Piano roll khi bật cả ba lớp, tắt riêng Bass, rồi bật lại. Khi phát, lớp nốt sáng hơn giữ màu theo vai trò. Kiểm tra cả giao diện tiếng Việt và tiếng Anh.
- Khi cảm âm bằng Audio → MIDI mà chưa phân lớp, màu tương ứng với vùng âm vực. Nốt dưới C3 màu đỏ, từ C3 tới E4 màu vàng, từ F4 trở lên màu xanh. Nguồn Bass dùng màu đỏ, giọng và giai điệu ngân nga dùng màu xanh. Màu hiển thị không sửa nốt hay âm thanh trong tệp MIDI.
- FL Pack trên bài mẫu chưa tách xuất Full Mix.mid, Chords.mid và Chords.txt. Full Mix.mid gồm một track thông tin nhịp và ba track nhạc. Sau khi tách SCNet bốn kênh, gói có thêm bốn WAV và bốn MIDI. Kiểm tra tempo và số chỉ nhịp của các tệp MIDI. Kiểm tra riêng phần chú thích FL Pack ở cả hai trạng thái.
- Thao tác này xuất tệp để nhập vào DAW. Không tạo dự án FL Studio và không tự đổi màu kênh trong FL Studio. Bài thử sử dụng âm thanh tổng hợp trong Harmonia.

Có thể chạy lại bằng --studio-check với STUDIO_POLISH=layout hoặc STUDIO_PRODUCER=all theo hướng dẫn kiểm thử 2.5 và 2.5.1. Quy trình có SCNet cần bộ xử lý UVR.
