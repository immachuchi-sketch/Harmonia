# Harmonia 3.0.1 · kiểm tra Windows x64

Ngày 17/12/2026. Bản chạy thử là `Harmonia.exe` ở chế độ release, dùng WebView2 và thư viện thử riêng. Giao diện có tiếng Việt và tiếng Anh. Bản Windows chưa ký số.

## Kết quả

| Hạng mục | Kết quả |
| --- | --- |
| Python, pytest | 174/174 |
| Tauri, Rust release | 2/2 |
| DSP, Rust release | 10/10 |
| Kiểm tra kiểu TypeScript, Vite, dựng EXE | Đạt |
| Thư viện Liquid Glass | Đối chiếu nguyên vẹn 40 tệp với eb79ea775ff7f099145a2731c4468dc756337fbf |
| WebView2 | WebGL2 hoạt động. Sáu nhóm chính cùng cao 48 px ở 1480 × 930. Các vùng được đo nằm trong cửa sổ. |
| Dạng sóng | Bốn stem thử có sai lệch cạnh trái so với dạng sóng chính là 0 px |
| Chế độ kính | Windows báo Acrylic, alpha 46/255. Dải sáng trên panel 4–6,5%, lớp tối trên lưới nốt 22%. |

## Cách kiểm tra lớp kính

- Chạy `node frontend/desktop-check.mjs <đường-dẫn-EXE>` sau khi chuẩn bị môi trường trong [hướng dẫn dựng](../src-tauri/README.md). Bộ kiểm tra mở thư viện riêng, thử phát, tạm dừng, tắt tiếng, đổi lượng tử hóa, tách bốn stem thử, chuyển thẻ và mở cài đặt.
- Đo kiểu CSS sau khi dựng. Mỗi host tĩnh trong vùng nhìn phải có `data-glass-ready`, nền trong, không có bóng và viền cũ. Kiểm tra nút lệnh ẩn, fallback, lớp đánh dấu của GlassTabs và canvas trực tiếp của popup. GlassTabs điều khiển điểm sáng bằng `data-glass-moving`. Popup, thanh trượt và công tắc có vòng đời riêng của thư viện.
- Qua các ảnh và phép đo, không phát hiện lớp nút cũ vẽ trùng với kính ở những trạng thái đã thử. Kiểm tra menu nguồn nốt, chế độ phân tích, xuất tệp, FL Pack, bộ lọc, metronome, lưới, đồng bộ, chọn nguồn phát và kiểu sóng. Thử rê chuột và đặt tiêu điểm vào 15 nhóm điều khiển. Thử thu gọn, phóng to, tiếng Anh ở 1100 × 715, tìm kiếm, sửa hợp âm, Guitar, lặp, Solo, kéo thanh âm lượng, mức stem và vị trí phát.
- UVR có hai lựa chọn Harmonia và UVR6. Đã mở phối model, kho model, MDX và tìm kiếm UVR6. Khi mở kho, 36 nút ngoài khung cuộn chưa được dựng. Kiểm tra thêm bảy vị trí cuộn bằng IntersectionObserver cho thấy toàn bộ các nút đó lần lượt nhận lớp kính khi hiện ra. Không có host tĩnh nào trong vùng nhìn thiếu trạng thái sẵn sàng.
- Khi phát bài mẫu trong 5 giây ở lần đo đầu, WebView2 ghi nhận khoảng 75 DrawFrame/giây và phân vị 95% của khoảng thời gian giữa hai callback là 15,2 ms. Đây là số đo cục bộ của trình kết xuất.

## Độ trong của cửa sổ

Trong Cài đặt, tắt **Nền tối đặc** rồi bấm **Lưu**. Bật lại công tắc để dùng nền đặc. Khi Windows từ chối hiệu ứng hoặc yêu cầu giảm độ trong, ứng dụng giữ nền đặc.

Đặt `HARMONIA_BACKDROP_PYTHON` trỏ tới Python của dự án để chạy thêm phép thử DWM. Đổi chỗ hai nửa nền đỏ và xanh phía sau cửa sổ. Ở chế độ trong, hiệu số đỏ trừ xanh thay đổi +263 ở bên trái và −273 ở bên phải. Ở chế độ đặc, mức thay đổi trung vị là 0. Đã kiểm tra riêng hai chế độ trong các lượt chụp không bị che. Trình kiểm tra từ chối ảnh khi cửa sổ khác chắn vùng đo.

[Xem nền màu](../docs/Clear.png) · [Nền trắng](../docs/White.png) · [Nền đặc](../docs/Harmonia.png) · [Nguồn MIDI](../docs/Source.png) · [Kiểu sóng](../docs/WaveStyle.png) · [Stem](../docs/Stems.png) · [UVR](../docs/UVR.png) · [UVR6](../docs/UVR6.png)

## Phạm vi

Đây là lần sửa giao diện. Chưa thử lại thu mic hay âm thanh hệ thống trực tiếp, tách trọn bài bằng CUDA hoặc UVR6, kéo thả sang FL Studio hay thao tác xóa dữ liệu. Kết quả không bao quát mọi cấu hình GPU, DPI và thiết bị âm thanh.

