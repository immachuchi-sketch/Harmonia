# Harmonia 3.0.2 · Windows x64

Ngày 17/12/2026. Kiểm tra trên EXE release, giao diện tiếng Việt và tiếng Anh, thư viện thử tách biệt.

## Chẩn đoán

Trên máy thử, cả hai phiên bản đều tạo 2 ngữ cảnh WebGL2. `engine.ts` dùng một bộ dựng chung cho các bề mặt, còn `controls/glass/runtime.ts` dùng một bộ dựng chung cho thanh trượt, công tắc và ô chọn. Các canvas riêng của nút nhận hình đã vẽ qua 2D. Trong các lượt thử không phát hiện mất ngữ cảnh, lỗi khởi tạo hay cảnh báo quá nhiều ngữ cảnh. Chưa có bằng chứng cho thấy giới hạn ngữ cảnh gây ra hiện tượng này.

Ở 3.0.1, nút vẫn có `data-glass-ready` nhưng màu lấy mẫu gần đen, nhất là các menu dùng nền đen làm màu kính. Bản mới dùng tông bạc cho nút và phần mở menu. Bộ dựng Vite thêm phản sáng dựa trên độ cong vào hai shader, trước khi ghép chữ và vùng trong suốt. Các thẻ tiếp tục dùng GlassLens khi chuyển lựa chọn.

## Đo pixel trên canvas

Trung bình RGB nhân alpha ở giữa thân nút, thang 0–255, cùng bài thử trên nền đặc. Cột cuối lấy cực đại trong 30% phía trên theo đường dọc qua tâm. Phép đo không lấy chữ và biểu tượng phía trên.

| Bề mặt | Thân 3.0.1 | Thân 3.0.2 | Phản sáng 3.0.2 |
| --- | ---: | ---: | ---: |
| Nhóm mở và thu âm | 22 | 58 | 105 |
| Chế độ phân tích | 6 | 62 | 110 |
| Toàn bài | 6 | 62 | 114 |
| Grid | 6 | 62 | 124 |
| Chọn phách | 6 | 62 | 125 |
| FL Pack | 6 | 62 | 122 |
| Nguồn MIDI | 6 | 62 | 127 |
| Cài đặt | 22 | 58 | 104 |
| VI | 22 | 58 | 105 |

Kiểm tra 28 bề mặt trung tính khi có sẵn stem. Kịch bản khởi tạo thư viện trống kiểm tra 27 bề mặt trước khi tách stem. Thanh chọn nguồn phát hiện sau khi tách. Kiểm tra CSS và canvas cho các thẻ, cửa sổ bật lên, cuộn kho model, công tắc, thanh trượt và hộp thoại. Các thẻ có vòng đời riêng của SDK. Thử rê chuột, đặt tiêu điểm, thu gọn, phóng to, mở lại thanh bên, chuyển ngôn ngữ, tìm kiếm, sửa hợp âm, Solo, kéo âm lượng và vị trí phát, chuyển UVR, UVR6 và MDX. Không thấy lớp điều khiển cũ chồng lên kính trong các trạng thái đã kiểm tra.

## Độ trong của cửa sổ

Bản cũ đã đặt alpha WebView2 bằng 0. Nền đặc được chọn mặc định trong hồ sơ cũ và che phần bên dưới. Hồ sơ Tauri mới dùng Acrylic 24/255. Bấm nút xếp lớp cạnh ghim để đổi ngay hoặc tắt **Nền tối đặc** rồi **Lưu** trong Cài đặt. Windows có thể dùng nền đặc khi giảm độ trong hoặc bật tương phản cao.

Đổi chỗ nền đỏ và xanh sau cửa sổ 1480 × 930. Hiệu số đỏ trừ xanh thay đổi +252 bên trái và −249 bên phải. Vùng chuyển tiếp trải qua nhiều pixel, cho thấy có làm mờ. Trung vị mức thay đổi tuyệt đối của hiệu số này tại thanh tiêu đề, thư viện, tiêu đề bài, sóng, lưới nốt, hợp âm và thanh phát lần lượt là 337, 269, 266, 262, 203, 267 và 268. Với nền đặc, trung vị thay đổi RGB là 0.

[Ảnh nền màu](../docs/Clear.png) · [Nền trắng](../docs/White.png) · [Nền đặc](../docs/Harmonia.png) · [Menu nguồn](../docs/Source.png) · [Stem](../docs/Stems.png) · [UVR6](../docs/UVR6.png)

## Chạy lại

- `node frontend/desktop-check.mjs <đường-dẫn-EXE>` sau khi [dựng](../src-tauri/README.md). Đặt `HARMONIA_BACKDROP_PYTHON` tới Python của dự án để đo DWM. Trình kiểm thử dùng DevTools Protocol, kiểm tra sự kiện mất ngữ cảnh và cảnh báo, giới hạn đỉnh ở 8, kiểm tra cả pixel và lớp kính đang hiển thị. Bản chạy thật đạt đỉnh 2, không có lỗi. Bốn stem DSP thẳng hàng với sóng chính, lệch 0 px.
- TypeScript, Vite và Cargo release đạt. Python 174/174, Tauri 2/2 và DSP 10/10. Chưa thử thu mic hoặc âm thanh hệ thống trực tiếp, tách nguyên bài bằng UVR6/CUDA, thao tác xóa, nhập vào FL Studio hay mọi tổ hợp GPU, DPI và driver. Bản EXE chưa ký số.

