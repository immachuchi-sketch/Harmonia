# Harmonia 3.0.4 cho Windows x64

**3.0.4** khôi phục bộ đệm hỏng khi còn tệp gốc, báo lỗi mở tệp bằng tiếng Việt và tiếng Anh, dọn tiến trình con khi hủy tác vụ hoặc đóng ứng dụng. Khi NVIDIA báo còn dưới 2 GiB VRAM, chế độ Auto dùng CPU cho BS-Roformer, Mel-Band và Kim. Chọn CUDA thủ công để bỏ qua ngưỡng này. Xem [báo cáo kiểm thử Windows](tests/results-windows-3.0.4.md).

**3.0.3** dùng kính trong cho nút, menu chọn, thẻ và thao tác lưu. Mép kính có khoảng trống riêng trong Cài đặt và bộ trộn stem. Màu nền của cửa sổ vẫn đổi bằng biểu tượng xếp lớp cạnh ghim. Xem [Cài đặt](docs/Settings.png), [bộ trộn](docs/Stems.png) và [báo cáo kiểm tra](tests/results-windows-3.0.3.md).

**3.0.2** thêm nút hình các lớp xếp chồng cạnh nút ghim. Bấm một lần để đổi giữa nền kính và nền đặc. Hồ sơ Tauri mới mặc định dùng Liquid Glass. Bản cập nhật giữ lựa chọn đã lưu. Xem [ảnh trên nền màu](docs/Clear.png), [nền trắng](docs/White.png) và [kết quả đo](tests/results-windows-3.0.2.md).

The layers icon beside Pin switches between Liquid Glass and Solid Dark and remembers the choice. The release adds directional light in the two shared WebGL2 renderers via `frontend/studio-light.ts` during the Vite build. The original library files are preserved.

**3.0.1** sửa lớp nền thừa khi rê chuột, cắt mất kính của danh sách chọn và hình ảnh lẫn vào chữ trong hộp thoại. Trong **Cài đặt**, tắt **Nền tối đặc** để nhìn xuyên qua cửa sổ hoặc bật lại để dùng nền đen. Bấm **Lưu** để ghi nhớ. Thẻ **UVR** có hai lựa chọn **Harmonia** và **UVR6**. Xem [báo cáo kiểm thử](tests/results-windows-3.0.1.md).

**3.0.0** dùng Tauri 2, React 19 và Tailwind CSS 4. Các bảng làm việc dùng nền đen. Nút, thanh trượt, thẻ và hộp thoại dùng [Liquid Glass UI](https://github.com/bilalgursen/liquid-glass/tree/eb79ea775ff7f099145a2731c4468dc756337fbf/src/components/liquid-glass). Các tệp trong `frontend/src/components/liquid-glass/` giữ nguyên từ bản gốc. Phần kết nối với ứng dụng nằm trong `frontend/src/controls.tsx` và `frontend/src/overlays.tsx`. Xem [kết quả kiểm thử](tests/results-windows-3.0.md).

**Piano roll** dùng nốt trắng theo mặc định. Để phân biệt nốt, bật **Cài đặt → Tô màu nốt theo lớp nhạc** rồi chọn **Lưu**. Giai điệu màu xanh, bass màu đỏ và hợp âm màu vàng. Lựa chọn này chỉ đổi cách hiển thị.


**2.8.0** thêm tab **UVR6** chạy trực tiếp UVR_CLI.exe của Ultimate Vocal Remover 6 trên máy. Tab **UVR** và các công cụ có sẵn của Harmonia vẫn dùng độc lập.

**2.7.2** giữ gain qua các đoạn tách UVR và làm sạch. Mặc định mới của UVR Studio là WAV 32-bit float. Stem cũ vẫn giữ nguyên. Để áp dụng bản sửa cho bài cũ, chạy lại trong tab **UVR** với cùng model và công thức. Lưu riêng các stem cũ cần giữ trước khi tách lại.

**2.7.1** sửa lỗi sóng nhạc bị trống khi nhiều vùng cùng yêu cầu dữ liệu lúc mở bài. Bản xem trước lấy từ kết quả phân tích đã lưu trong lúc dựng sóng chi tiết.

Phân tích hợp âm, cảm âm từ tệp hoặc mic và đưa nốt MIDI vào FL Studio. Giao diện Liquid Glass có tiếng Việt và tiếng Anh. Giải nén cả thư mục và chạy **Harmonia.exe** bên cạnh thư mục **worker**. Gói Windows có Basic Pitch và bộ xử lý CPU. Cần Microsoft Edge WebView2 Runtime và bộ giải mã đa phương tiện của Windows. Bản dựng cá nhân này chưa ký số.

[Đo hiệu năng Windows 2.7](tests/results-windows-2.7.md) · [Kiểm thử Grid / Sync](tests/results-windows-2.6.md) · [MIDI mẫu](examples/Mua-qua-hien-96BPM.mid) · [Màu nốt và FL Pack 2.5.2](tests/results-windows-2.5.2.md) · [Kiểm thử giao diện 2.5.1](tests/results-windows-2.5.1.md) · [Kiểm thử 2.5](tests/results-windows-2.5.md)

![Harmonia trên Windows với dạng sóng, hợp âm và piano roll](docs/Harmonia.png)

[Xem chế độ Liquid Glass trong suốt](docs/Clear.png)

## English quick start

Extract the entire folder and open **Harmonia.exe** on Windows 11 x64 with WebView2. Keep the entire **worker** folder beside the executable. For color-coded notes, turn on **Settings → Color notes by layer** and save. The app opens in Vietnamese. Click **VI** at the bottom of the library or choose **Cài đặt → Ngôn ngữ → English → Lưu**. In a small window, use the sidebar icon at the upper left first. The app remembers the language and the last track locally.

**Window and glass.** Drag the top bar to move the window or double-click it to maximize or restore. Drag an edge or corner to resize. In **Settings**, switch **Solid Dark** off for Liquid Glass or on for an opaque window, then click **Save**. Closing without saving restores the previous mode. Windows blurs the live desktop behind the window. WebView2 can bend and magnify content drawn inside Harmonia, such as the waveform beneath the playback handle. The app uses a solid backdrop when system transparency is disabled or high contrast is active.

**Read the waveform.** Choose **Settings → Waveform style**. **Off** draws a silver peak envelope with RMS shading. **Color map** uses the spectral centroid of each time slice, from coral for bass through warm white to mint for treble. **Multiband** layers the three filtered bands. The preview, timeline, transport and stem rows update together.

**Navigate.** Switch between Bars:Beats and Min:Sec. Drag the centre of the overview to pan or either end to zoom. Ctrl+wheel zooms at the pointer. Use Shift+wheel or drag with the middle button to pan. Right-drag or Ctrl+drag on the ruler to loop, double-click to clear. The grid snaps seeks and loop points. Follow tracks playback.

**Grid / Sync.** Click the waveform to pause at the first kick. Enable **Snap peak** to refine the position, then click **Set beat 1**. Shift-drag to move the grid, or click the offset for numerical entry. Alt-drag a later bar onto its kick to set the tempo. Double-click BPM to type a value, drag or scroll to adjust by 0.1, or hold Shift for 0.01. Press T four to eight times for tap tempo. For variable tempo, click **+ Marker** near a beat, then drag its triangle or edit the BPM beside the selected marker. C toggles the metronome. The grid is saved with the library track.

**Align to bar 1** is enabled by default. It trims or pads stem audio and sets MIDI tick zero to the first downbeat. Disable it to keep the original lead-in in both formats. For variable tempo, import the MIDI tempo map into the DAW project and place all WAV tracks at the same origin. A notes-only import can leave the project tempo unchanged.

**UVR Studio.** On a new PC, extract the source archive and run `./install.ps1 -UVR` once. Open **UVR → Harmonia → Model manager** and select the existing UVR5 or UVR6 `models` folder. Harmonia can also detect a registered install. Compatible weights are verified and reused locally. Missing weights and configs download on demand. Choose a single model or an ensemble preset, select the outputs and export WAV 16/24 or FLAC. In Stems, separate the backing first, optionally expand the drum kit or split lead and backing vocals, then compare Raw and Cleaned during playback.

**Produce.** Drop audio or MP4, MKV and WebM video, or record the default Windows output with **Record system audio**. Set the downbeat with the flag, adjust BPM with ÷2 or ×2 and toggle the metronome with C. Open MIDI cleanup beside the preview to quantize, trim short notes or snap to scale. Pin or shrink the window while working in your DAW. M and S mute or solo the selected stem. Drag WAV and MIDI buttons into FL Studio. A long first render may require dragging again. Press Ctrl+E to create an FL Pack with the arrangement, chord MIDI and text plus WAV and MIDI for each available stem. The pack uses cleaned stems when available. A new split replaces the most recent cached set, so export versions you want to keep.

**Transcribe one instrument.** In **Stems**, separate the audio and choose **Analyze stem**. Check the source above the timeline. Audition the resulting notes with **MIDI preview**, then use **Save MIDI**. The source picker returns to **Full Mix**. The most recent stem set is cached for library tracks. **Drum hits** estimates kick, snare and closed hi-hat for General MIDI channel 10.

**Listen and edit.** Drop an audio file or click **Open audio**. An empty library opens a 30-second practice track paused on first launch. Press **Space** to play, click the waveform to seek, drag across it to loop and use the mouse wheel to zoom. Use the arrow keys to step between chords, **E** to edit, **L** to toggle loop and **Ctrl+Z** to undo.

**Playback controls.** Drag the playback or volume handle for a magnified view. Click **Speed**, **Pitch** or **Transpose** to open a slider. Drag or use the arrow keys. Choose **Apply** or press **Enter** on the slider to confirm. **Esc** cancels. **Reset** selects 1× speed or zero semitones for confirmation. Speed and pitch affect monitoring. Transpose changes the displayed and exported notes.

**Read the notes.** Arrangement uses gold for chords, red for bass and sky blue for melody. Sounding notes brighten in their own color. Unclassified transcriptions use low, middle and high pitch ranges. Hover over **FL Pack** to check which files will be written. The pack contains files for import into your DAW.

**Export to a DAW.** In the piano roll, select **Audio → MIDI** for polyphonic material, **Hum → MIDI** for a single vocal line or **Arrangement** for chord, bass and melody layers. Click **MIDI preview** to audition the selected notes and **Save MIDI** or **Ctrl+S** to write a `.mid` file. Drag it into an instrument’s piano roll in FL Studio and check the project tempo. The included example uses 96 BPM. Use **…** for multitrack MIDI, MusicXML, printable chord sheets, JSON, CSV or TXT.

**Record a melody.** Choose **Record voice** and select your input. Press **Start recording**, hum one note at a time and press **Stop and convert**. Processing runs locally. The take is temporary and limited to five minutes. Save MIDI before changing tracks or quitting. The Windows executable is unsigned.

## Bắt đầu

1. Giải nén xong, mở **Harmonia.exe**. Bấm **VI** ở cuối thư viện hoặc vào **Cài đặt → Ngôn ngữ** để đổi ngôn ngữ. Nếu thư viện đang ẩn, bấm biểu tượng thanh bên ở góc trên bên trái.
2. Kéo một bài vào cửa sổ hoặc chọn **Mở tệp nhạc**. Hỗ trợ WAV, FLAC, MP3, OGG Vorbis, M4A AAC và lấy luồng âm thanh từ MP4, MKV, WebM. Dùng tệp không có DRM, dài từ 0,45 giây đến 60 phút.
3. Khi mở lần đầu với thư viện trống, **Mưa qua hiên** tự mở ở trạng thái tạm dừng. Từ lần sau, Harmonia mở lại bài gần nhất. Ứng dụng tự tổng hợp một bản nhạc luyện tập dài 30 giây và chạy cùng bộ phân tích với mọi tệp khác. Không nạp đáp án vào giao diện.
4. Bấm **Space** để phát hoặc tạm dừng. Bấm ← hoặc → để chuyển hợp âm. Nhấp waveform để tua, lăn chuột để phóng, kéo ngang để lặp. Nút lặp cho phép nhập mốc A và B hoặc tắt lặp. Tua ra ngoài vùng lặp cũng tắt lặp.
5. Chọn **Lưu MIDI** hoặc nhấn **Ctrl+S** để lưu nguồn nốt đang chọn trong Piano roll. Nút **…** mở các tùy chọn xuất khác. Thư mục Downloads thường cho phép ghi tệp khi chính sách Windows giới hạn quyền ghi vào Documents. Tệp gốc không bị sửa.

Phân tích chạy nền trên tệp, sau đó dòng hợp âm và piano roll bám theo thời gian phát. Với mic, ứng dụng nhận dạng sau khi bạn dừng bản thu. Khi đổi bài, tác vụ mới cần hoàn tất trước khi có thể phát bài đó. **Tạm dừng** và **Hủy** được xử lý tại ranh giới từng khối, có thể trễ trong lúc mở model hoặc xử lý một khối Demucs.

## Dùng UVR6 đã cài trên Windows

1. Mở bài nhạc, chọn **UVR → UVR6**. Harmonia đọc danh sách model từ UVR6 lần đầu khi mở tab. Nếu Windows chưa nhận diện thư mục cài, dùng nút thư mục bên cạnh phiên bản và chọn nơi có `UVR.exe`, `UVR_CLI.exe` và `models`. Dùng nút làm mới sau khi cài thêm model.
2. Chọn **Phối model** hoặc một model trong MDX-Net, VR Arc hoặc Demucs. Nếu có đủ hai model Kim Inst V2 và V1 (E), Harmonia chọn sẵn cả hai và dùng Average / Average. Các số 1× đến 10× là trọng số khi lấy trung bình. Chọn đúng cặp stem mà các model hỗ trợ. Khi chọn thiết bị tự động, UVR6 quản lý việc dùng GPU. Chọn CPU để chạy trên bộ xử lý.
3. Nhấn **Tách bằng UVR6**. Nguồn là toàn bộ bản phối gốc trong Harmonia, kể cả khi bạn đang nghe riêng một stem. Harmonia giữ âm thanh ở 44,1 kHz, gửi WAV float 32 bit và tắt chuẩn hóa cùng limiter trong UVR6. Bộ thiết lập này tách biệt với cài đặt của cửa sổ UVR6. Trong lúc xử lý, Harmonia hiện giai đoạn, thời gian đã chạy và nút hủy.
4. Sau khi tách thành công, kết quả thay bộ stem hiện tại. Hãy xuất bản cũ trước nếu muốn giữ cả hai. Khi đã chọn UVR → UVR6, Harmonia chuyển sang **Stem** để nghe, xuất WAV, cảm âm và đưa vào FL Pack. Hủy trong lúc chạy giữ nguyên kết quả trước.

Bản Windows không phân phối lại UVR6 hoặc model của UVR6. Đã kiểm tra trên UVR6 6.0.1 với giao diện dòng lệnh có `list-models` và `separate`. Các công cụ nằm ngoài hai lệnh này vẫn dùng trong ứng dụng UVR6.

## Từ UVR tới FL Studio

1. Mở **UVR → Harmonia → Kho model → Liên kết thư mục** hoặc vào **Cài đặt → Liên kết thư mục UVR**. Chọn thư mục `models` của UVR5 hoặc UVR6, bao gồm các thư mục con. Nếu Windows có thông tin cài đặt Ultimate Vocal Remover, Harmonia tự dò đường dẫn. Kiểm tra trạng thái của model trước khi tải. Chỉ các model có cấu hình và mã kiểm tra được hỗ trợ mới dùng được.
2. Chọn **Tách âm** để chạy một model. Chọn **Phối model** để dùng công thức có sẵn hoặc phối từ hai model tương thích. Chọn kênh đầu ra. WAV 32-bit float giữ được đỉnh vượt 0 dBFS trong tệp. WAV 16 bit, WAV 24 bit và FLAC 24 bit vẫn có sẵn nhưng có thể cắt đỉnh nếu tín hiệu vượt giới hạn. Khi nghe riêng stem quá lớn, giảm mức phát. Để giữ tương quan âm lượng, chỉ bật giảm nhiễu khoảng nghỉ và chuẩn hóa đỉnh thực khi cần. Xem nhật ký, thời gian còn lại ước tính và hủy nếu cần. Trên máy mới, xem mục **Cài từ mã nguồn hoặc bổ sung model** để cài bộ xử lý UVR.
3. Chọn **Stem** để nghe riêng, đổi mức âm, làm sạch hoặc cảm âm. Với bản thu có nhịp lấy đà, đưa con trỏ đến phách đầu và bấm biểu tượng cờ cạnh BPM. Dùng **÷2**, **×2** để sửa tốc độ nhận diện. Bấm **C** bật máy đếm nhịp, mở mũi tên bên cạnh để chỉnh âm lượng.
4. Vào **Piano roll**, mở nút thanh trượt cạnh **Nghe MIDI**. Chọn lưới 1/16, 1/8, 1/4, 1/8T hoặc tắt. Kéo ngưỡng 0–150 ms để loại nốt quá ngắn. Có thể bỏ nốt ngoài giọng hoặc đưa về nốt gần nhất trong giọng. Các bộ lọc áp dụng khi nghe và xuất, giữ nguyên dữ liệu nhận diện. Bộ lọc giọng bỏ qua kênh trống.
5. Kéo **WAV** vào Playlist, kéo **MIDI** vào Piano roll của nhạc cụ hoặc bấm để lưu. Với tệp cần xử lý lâu, chờ thông báo sẵn sàng rồi kéo lại nếu đã nhả chuột. Có thể xuất riêng **MIDI hợp âm**. Mỗi MIDI có tempo và số chỉ nhịp. Mốc phách 1 được ghi thành marker trong các tệp của FL Pack. Kiểm tra lại BPM và căn ô sau khi nhập vào DAW. MIDI chứa các mốc thay đổi tempo.
6. Rê chuột lên **FL Pack** để xem gói sẽ có những tệp nào. Bấm **FL Pack** hoặc **Ctrl+E** rồi chọn thư mục đích. Đây là thư mục tệp để nhập vào FL Studio, không tạo dự án `.flp`. Harmonia tạo thư mục `Tên bài - 96.000BPM - C Major` theo thông tin bài. Gói luôn có `Full Mix.mid` (hợp âm, bass, giai điệu), `Chords.mid` và `Chords.txt`. Mỗi stem hiện có thêm một WAV và một MIDI. Khi kéo WAV hoặc xuất FL Pack, kết quả UVR Studio 32-bit float giữ nguyên định dạng này. Các trường hợp khác dùng WAV 24 bit. Gói ưu tiên bản sạch khi có, nếu chưa làm sạch sẽ lấy bản gốc. Muốn đủ WAV, hãy tách trước khi xuất. Tên trùng được đánh số để bảo toàn gói cũ.

![Phối hai model trên cùng cặp giọng và nhạc nền](docs/UVR.png)

### Căn nhịp trước khi xuất

![Chỉnh nhịp trực tiếp trên waveform](docs/Sync.png)

1. Mở **Grid / Sync** phía trên waveform. Nhấp vào tiếng kick đầu tiên để dừng và đặt con trỏ. Bật **Bám đỉnh** nếu cần tìm đỉnh âm gần nhất trong ±55 ms, rồi bấm **Đặt phách 1**. Khi có stem trống, Harmonia ưu tiên tín hiệu đó. Kiểm tra lại bằng **C** vì nhạc có lấy đà hoặc ít tiếng trống có thể làm bộ dò nhầm phách mạnh.
2. **Shift + kéo** dịch toàn bộ lưới. Dùng các nút ±1 và ±10 ms để căn chi tiết. Bấm số ms để nhập trực tiếp, kể cả số âm nếu cần thêm im lặng trước tệp.
3. Nếu càng về cuối bài càng lệch, **Alt + kéo** một vạch ô sau phách 1 vào đúng tiếng kick. Ví dụ, kéo đầu ô 33 nếu ô đầu đã khớp. Harmonia tính tốc độ từ mốc trước vạch đó. Nhấp đúp số BPM trên đầu cửa sổ để nhập ba chữ số thập phân, kéo hoặc lăn chuột để chỉnh 0,1 BPM, giữ **Shift** để chỉnh 0,01 BPM. Nhấn **T** theo nhạc từ 4 đến 8 lần để ước lượng tempo. BPM tính theo nốt đen, 6/8 có sáu phách móc đơn.
4. Với bản thu thay đổi tempo, nhấp gần phách cần chỉnh rồi bấm **+ Mốc**. Kéo tam giác trên thước để đổi vị trí hoặc nhập tốc độ đoạn tiếp theo ở nút cạnh danh sách mốc. Nút **−** xóa mốc đang chọn. Phách đầu mỗi ô có tiếng click cao hơn. Nhấp chuột phải và kéo khi đang bám **Ô nhịp** để lặp theo ô.
5. **Căn về ô 1** bật mặc định. Tất cả stem xuất ra và MIDI dùng chung điểm bắt đầu. Khi cắt giữa âm thanh, bản xuất tăng âm từ 0 trong khoảng 2 ms. Nốt đang ngân được giữ từ tick 0. Tắt tùy chọn để giữ phần lấy đà cho cả WAV và MIDI. Các thao tác này không thay đổi tệp gốc.
6. Với bài đổi tempo, nhập cả bản đồ tempo vào dự án DAW, rồi đặt các stem tại cùng một điểm. Kiểm tra cả đầu và cuối bài. Khi chỉ kéo nốt vào Piano roll, dự án có thể vẫn giữ tempo cũ. Các mốc điều khiển lưới và bản đồ MIDI, không kéo giãn tệp WAV thành một tốc độ cố định.

### Chọn công thức

- **Giọng hát sạch** phối BS-Roformer Viperx 1297 và Mel-Roformer Viperx 1143. Thử Average / Average trước. Với âm lẫn mạnh, thử Min / Max Spectrum rồi nghe lại các âm cuối câu.
- **Nhạc nền sạch** phối Kim Inst V2 và V1 (E). Có thể thêm BS-Roformer Inst EXP. Phối phổ hỗ trợ FFT 2048 hoặc 4096 với bước FFT/2 hoặc FFT/4.
- **Trống sạch** tách nhạc nền bằng Kim Inst V2 trước khi lấy trung bình trống của SCNet-XL và HTDemucs ft. **DrumSep** tiếp tục tách kick, snare, hi-hat, toms, crash và ride. Công thức làm khô giọng chạy khử vang, tiếng vọng và nhiễu. Chất lượng phụ thuộc bản phối, nên nghe A/B trước khi giữ kết quả.
- Khi liên kết model, Harmonia kiểm tra trọng số lúc sử dụng và tận dụng liên kết cứng nếu hệ thống tệp cho phép. Máy có thể cần dung lượng cho bản sao trên ổ khác. Tệp cấu hình hoặc model còn thiếu sẽ tải riêng. Thư mục UVR gốc được giữ nguyên.

### Thu và thao tác nhanh

Bấm **Thu âm hệ thống** để thu đầu ra mặc định của Windows qua WASAPI. Mọi âm thanh phát qua thiết bị này có thể lọt vào bản thu, kể cả thông báo. Dừng để lưu WAV và mở bản thu trong Harmonia, hoặc hủy để bỏ. Thời lượng tối đa 60 phút. Để ngân nga qua mic, dùng **Thu giọng**.

Dùng nút ghim trên thanh tiêu đề để giữ cửa sổ trên cùng hoặc chọn trình phát thu gọn. **Space** phát hoặc dừng, **L** bật hoặc tắt lặp, **M** và **S** tắt tiếng hoặc nghe riêng hàng đã chọn. **Ctrl + lăn** phóng theo con trỏ. **Shift + lăn** cuộn ngang.

## Dạng sóng và cảm âm từng stem

Vào **Cài đặt → Kiểu sóng nhạc**. Xem trước trên bài hiện tại, chọn kiểu hiển thị rồi bấm **Lưu**. Đóng hộp thoại để hủy thay đổi.

| Kiểu | Dữ liệu hiển thị |
| --- | --- |
| Off | Đỉnh sóng màu bạc và lớp năng lượng RMS ở giữa. |
| Color map | Mặc định. Trọng tâm phổ FFT của mỗi cột quyết định màu từ đỏ san hô qua vàng kem đến xanh bạc hà. |
| Multiband | Ba lớp trầm, trung và cao với tần số phân chia 180 Hz và 3.200 Hz. |

Dạng sóng lấy cảm hứng từ cách hiển thị của FL Studio. Màu được tính từ âm thanh bằng thuật toán riêng của Harmonia và thay đổi theo từng bản thu.

## Timeline và tách stem

| Thao tác | Kết quả |
| --- | --- |
| Bấm **Ô · Phách** hoặc **Phút · Giây** | Đổi đơn vị thước. Vạch ô dựa trên BPM, số chỉ nhịp và mốc ô đầu. |
| Kéo giữa thanh nhỏ trên thước, giữ nút giữa rồi kéo hoặc **Shift + lăn** | Cuộn dọc theo bài. |
| Kéo hai đầu thanh nhỏ hoặc **Ctrl + lăn** | Thu phóng. Con lăn lấy vị trí chuột làm tâm. |
| Bấm trái trên thước | Tua đến vị trí đã chọn. |
| Kéo chuột phải hoặc **Ctrl + kéo** | Tạo vùng lặp, kéo gần một đầu để đổi mốc. Nhấp đúp thước để xóa. |
| Chọn mức bám lưới | Tự do, ¼ phách, ½ phách, phách hoặc ô nhịp. |
| Bấm biểu tượng hai mũi tên cạnh lưới | Bật hoặc tắt tự cuộn theo con trỏ. Khi dừng, có thể cuộn để xem đoạn khác. |

Mở **Stem**, chọn **Chế độ tách**, **Model tách stem** rồi bấm **Tách stem**. Windows có thể cần tải vài GB ở lần đầu. Xem thiết bị thực tế và tiến độ trong lúc chạy. Có thể hủy, hoặc chọn CPU trong Cài đặt nếu bộ nhớ GPU hạn chế. Nếu thiếu UVR, dùng **Tách nhanh DSP** hoặc cài bộ xử lý theo hướng dẫn cuối trang.

- **Nhanh** giữ giọng, trống, bass và nhạc cụ còn lại. **Tiêu chuẩn** tách thêm guitar và phím đàn.
- **Mở rộng** ước lượng thêm các nhóm nhạc cụ. Mel-Band Karaoke tách giọng chính và bè. Nếu không bật tách riêng sáu thành phần bộ trống, DrumSep gom hi-hat, ride và crash thành **Bộ gõ**. Mega 53 ước lượng dây, synth, kèn đồng và kèn gỗ từ phần còn lại. Tín hiệu quá nhỏ sẽ bị ẩn. Nếu một bước bổ sung thất bại, tiêu đề ghi bước đã bỏ qua và kênh cha giữ phần âm thanh đó. Kênh có tín hiệu vẫn có thể chứa âm lẫn.
- Quy trình UVR của thẻ **Stem** lấy giọng bằng BS-Roformer hoặc Mel-Roformer theo cấu hình và dùng Kim Inst V2 hoặc V1 (E) cho nhạc nền. Bước tách nhạc cụ nhận nhạc nền đã xử lý. Có thể chọn SCNet-XL, HTDemucs ft hoặc HTDemucs 6s tùy nhu cầu. Tách sâu giọng chính và bè hoặc sáu thành phần bộ trống là tùy chọn.

![Các kênh cùng bám theo thước nhịp](docs/Stems.png)

1. Bấm **S** để nghe riêng, **M** để tắt tiếng và kéo thanh âm lượng để cân bằng khi nghe. Mỗi kênh có dạng sóng cùng mốc thời gian. Cuộn danh sách để xem các kênh bên dưới.
2. Bấm **Làm sạch** hoặc **Làm sạch tất cả**. Có thể chọn khử vang và tiếng vọng, lọc tạp âm hoặc giảm âm lẫn bằng model. Ba tùy chọn DSP là lọc dưới 30 Hz (trừ bass, trống và bộ gõ), giảm nhiễu ở khoảng nghỉ và chuẩn hóa đỉnh thực với mức đích −1 dBTP, đo ở 4×. Thời lượng được giữ nguyên.
3. Mỗi lần xử lý dùng lại stem gốc. Trong khi phát, nhấn **Gốc** hoặc **Đã sạch** trên hàng để đổi bản nghe. Nhãn hiển thị bản đang dùng. **WAV** xuất chính bản đó ở stereo 44,1 kHz, theo định dạng đã chọn và tùy chọn **Căn về ô 1**. Thanh âm lượng nghe thử không tác động đến bản xuất.
4. Chọn **Cảm âm** để xem nốt trên Piano roll, hoặc **MIDI** để phân tích rồi lưu ngay. Trống và bộ gõ có tùy chọn nhận diện theo General MIDI kênh 10. Đổi sang **Toàn bài** để mở lại bản phân tích ban đầu. Xuất các phiên bản muốn giữ trước khi chạy lần tách khác.

## Cửa sổ Liquid Glass

Từ 3.0.2, **Liquid Glass** là giao diện mặc định cho hồ sơ Tauri mới. Các hồ sơ đã lưu giữ nguyên lựa chọn. Để đổi, vào **Cài đặt**, bật hoặc tắt **Nền tối đặc** rồi bấm **Lưu**. Di chuột lên đoạn hợp âm ngắn để xem tên đầy đủ, bậc, thời gian và độ tin cậy. Dùng Ctrl + lăn để phóng tại vị trí đó.

Kéo vùng trống trên thanh trên cùng, cao 38 px, để di chuyển cửa sổ. Nhấp đúp để phóng to hoặc khôi phục. Kéo cạnh hoặc góc để thay đổi kích thước. Ba nút bên phải lần lượt dùng để thu nhỏ, phóng to hoặc khôi phục, và đóng. Ở giữa thanh là thông tin nguồn âm thanh và bộ phân tích.

Vào **Cài đặt** và tắt **Nền tối đặc** để xem trước **Liquid Glass**. Nếu hình nền sáng hoặc nhiều chi tiết, thử nền Studio để dễ đọc tên hợp âm. Bấm **Lưu** để giữ lựa chọn cho lần sau. Đóng hộp thoại mà không lưu sẽ khôi phục chế độ ban đầu.

Windows làm mờ hình nền và các cửa sổ phía sau Harmonia. WebView2 tạo hiệu ứng khúc xạ ở viền kính và phóng đại phần nội dung bên trong Harmonia, chẳng hạn dạng sóng dưới nút tua. Bộ lọc này chỉ xử lý hình ảnh do ứng dụng vẽ. Hiệu ứng nền và góc cửa sổ phụ thuộc vào phiên bản Windows. Tắt hiệu ứng trong suốt của hệ thống hoặc bật độ tương phản cao để dùng nền đặc. Giảm chuyển động trong hệ thống giúp bỏ hiệu ứng trượt giữa các thẻ.

## Từ âm thanh sang MIDI

**Tệp nhạc.** Ở chế độ Cân bằng hoặc Độ chính xác cao, kéo thả một bài là đủ để chạy cảm âm đa âm. Nguồn **Audio → MIDI** trả về nốt, thời gian và lực nhấn ước lượng bằng Basic Pitch. Chế độ Nhanh và bài luyện tập mở sẵn ở **Bản phối**. Chọn **Audio → MIDI** trong Piano roll để chạy riêng phần nhận nốt khi cần.

**Bản phối.** Trong Piano roll, hợp âm màu vàng, bass đỏ và giai điệu xanh dương. Nốt đang phát sáng hơn và vẫn giữ màu của lớp. Với bản chép nốt chưa chia lớp, màu chỉ cao độ từ trầm tới cao. Màu chỉ dùng để hiển thị trong Harmonia. Nhấp tên từng lớp để bật hoặc tắt. Muốn lấy riêng giai điệu, tắt Hợp âm và Bass trước khi lưu. Nút **Nghe MIDI** phát tiếng tổng hợp từ các nốt được chọn. Dùng **Nghe âm gốc** để đối chiếu tại cùng vị trí. Với một piano hoặc guitar, nên thử Audio → MIDI trước. Với bản thu nhiều nhạc cụ, các nốt có thể lẫn nhau hoặc bị thiếu.

**Ngân nga.** Chọn **Thu giọng → Micrô → Bắt đầu thu**, ngân từng nốt, rồi chọn **Dừng và tạo MIDI**. Hãy thu từ nửa giây đến 5 phút. Khi có kết quả, bấm phím ← và → để dò từng nốt, xem tên, lực nhấn và cao độ. Nút loa phát riêng nốt đó. Với giọng thu sẵn, mở tệp rồi chọn **Ngân nga → MIDI**. Bộ dò YIN hợp với một giọng rõ, ít nhạc nền. Tiếng ồn, rung giọng mạnh, hai người cùng hát hoặc tiếng loa ngoài có thể tạo nốt thừa. Ưu tiên dùng tai nghe.

**Quyền riêng tư.** Chỉ nút Bắt đầu thu mới bật mic. Có thể hủy khi đang thu. Bản thu được xử lý trên máy, dùng bộ nhớ và tệp tạm trong phiên, không vào thư viện. Hãy lưu MIDI trước khi chuyển bài hoặc thoát. Nếu ứng dụng bị tắt bất thường, thư mục tạm có thể còn lại. Nếu không mở được mic, kiểm tra mic mặc định, quyền mic cho ứng dụng desktop của Windows và ứng dụng khác đang chiếm thiết bị.

## Chọn chế độ

| Chế độ | Xử lý | Trường hợp dùng |
|---|---|---|
| Fast | DSP, tách bass theo dải tần, nhạc lý, giải mã chuỗi | Xem nhanh hợp âm và nhịp trên CPU |
| Balanced | DSP và mạng Basic Pitch với cửa sổ chồng lấn | Điểm bắt đầu phù hợp cho hầu hết tệp, có bass và melody |
| High Accuracy | Tăng độ chồng lấn giữa các cửa sổ AI | Thử lại bài nhiều lớp âm thanh, mất thêm thời gian và không bảo đảm luôn đúng hơn |

Đổi chế độ ở góc dưới bên trái, sau đó chọn **Phân tích ở chế độ này**. Mỗi chế độ có bản lưu riêng theo SHA-256 của nội dung, chế độ và phiên bản thuật toán. Mở lại sẽ đọc từ SQLite, đồng thời giải mã âm thanh để phát. Bấm biểu tượng lịch sử cạnh tên thư viện để xem các lần phân tích mới. Nút × trên bài chỉ gỡ bản ghi, dữ liệu và lịch sử cục bộ của bài khỏi thư viện.

**Cài đặt** hiển thị CPU, RAM, GPU NVIDIA và VRAM. Auto ưu tiên CPU cho bài dưới 3 phút để tránh chi phí mở tiến trình CUDA. Có thể buộc dùng CPU hoặc CUDA cho phân tích AI mới trong phiên. Nếu không dùng được CUDA, ứng dụng tự chuyển về CPU. Thanh trên cùng ghi bộ xử lý đã dùng để tạo kết quả. Đổi thiết bị không làm mất cache.

## Chỉnh sửa và phối nhạc

- **Hợp âm** chia theo tempo, số chỉ nhịp và mốc ô đầu tiên. Nhấp hợp âm để tua. Nhấp đúp hoặc nhấn **E** để sửa tên, nốt MIDI và giây bắt đầu, chia tại con trỏ hoặc gộp với hợp âm sau. Tên thay đổi sẽ xếp lại nốt. Có thể tự nhập voicing, chẳng hạn `48 55 59 64`. Dùng N cho khoảng không có hợp âm. Dùng dấu # và b, chẳng hạn F#m7, Bbmaj7, C/E.
- Hỗ trợ 12 nốt gốc và 22 cấu trúc gồm major, minor, 7, maj7, m7, sus2, sus4, dim, aug, add9, 9, maj9, m9, m7b5, dim7, 6, m6, madd9, 7sus4, 11, 13, m11. Slash chord dựa trên nốt bass. Nhãn mặc định được chuẩn hóa theo tên nốt tương đương.
- Nút thanh trượt ở cạnh **Stem** cho phép căn theo beat hoặc bar, chỉnh tên đoạn và giọng cục bộ, hoặc khôi phục kết quả ban đầu. **Ctrl+Z** hoàn tác tối đa 12 bước trong phiên bài hiện tại. Các sửa đổi trên toàn bài được lưu tự động. Nhấp vào cụm Giọng, BPM, Nhịp để chỉnh thủ công. Nhấp đúp dải tên đoạn để sửa Intro, Verse, Chorus, Bridge, Drop và Outro.
- Bật **I · IV · V** để xem bậc theo giọng chung. Cột bên phải có chức năng hòa âm, nốt, gợi ý thay thế và mở rộng. Chọn gợi ý để nghe rồi quyết định có áp dụng hay không. Sơ đồ guitar dùng E A D G B E, từ trầm đến cao. × là bỏ dây, ○ là dây buông. Với hợp âm nhiều nốt có thể lược bớt nốt, nên kiểm tra lại thế tay.
- **Piano roll** có các lớp hợp âm, bass và giai điệu. Bàn phím cho phép bấm từng nốt. Chọn Piano hoặc Synth rồi bấm biểu tượng loa để nghe hợp âm. Piano là âm sắc tổng hợp.
- Kéo nút tua hoặc âm lượng để phóng đại vùng ngay dưới nút. Bấm **Tốc độ**, **Cao độ** hoặc **Dịch tông** để mở thanh trượt. Kéo hoặc dùng phím mũi tên rồi bấm **Áp dụng** hoặc nhấn **Enter** trên thanh trượt. Nhấn **Esc** để hủy. Nút **Mặc định** chọn lại tốc độ 1× hoặc 0 bán âm, cần bấm **Áp dụng** để xác nhận.
- **Tốc độ** giữ nguyên cao độ. **Cao độ** thay đổi âm thanh theo bán âm. **Dịch tông** đổi hợp âm, giọng và các nốt xuất ra, không đổi âm thanh của tệp. Muốn nghe và xem cùng tông mới, đặt Cao độ và Dịch tông bằng nhau. Dịch tông là tùy chọn hiển thị và xuất trong phiên.
- **Stem** còn hỗ trợ tách nhanh DSP và Hybrid Demucs. **Phân tích lại từ nhạc cụ** thay chuỗi hợp âm và bass, giữ tempo, giai điệu và các đoạn.

## Xuất cho DAW

**FL Studio.** Mở Piano roll của một nhạc cụ có tiếng, kéo tệp `.mid` vào hoặc dùng **Ctrl+M**. Chọn các kênh muốn nhập. Kiểm tra BPM của dự án để khớp tốc độ với bản thu. Trong lần thử với FL Studio 2026, Piano roll nhận nốt và lực nhấn nhưng vẫn giữ BPM đang đặt trong dự án. Đặt 96 BPM nếu thử bài Mưa qua hiên. Xem [hướng dẫn nhập MIDI của Image-Line](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/automation_midiimport.htm).

**Lưu MIDI** ghi nốt từ nguồn đang xem trên Piano roll. Một lớp dùng SMF loại 0. Nhiều lớp dùng SMF loại 1 và tách kênh. Tất cả dùng 960 tick trên nốt đen. Mốc đầu tệp theo tùy chọn **Căn về ô 1**. Lệnh này không thay đổi nhạc cụ đang chọn bằng Program Change.

**… → MIDI** mở bộ xuất bản phối ban đầu, dùng SMF loại 1. Track đầu chứa tempo, số chỉ nhịp và marker. Chọn Chords, Bass và Melody độc lập. Các track nhạc dùng cặp note_on và note_off theo mốc giây của từng sự kiện, kênh riêng và chương trình GM. Kéo tệp .mid vào DAW, cho phép nhập tempo và tách theo track nếu DAW hỏi. Mỗi đoạn dùng tempo tương ứng với mốc trên thước. Đổi tốc độ nghe không thay đổi nhịp MIDI.

MusicXML chia ô theo số chỉ nhịp từ đầu tệp, nối nốt vượt vạch ô, có thể cần chỉnh chính tả nốt, lấy đà và trường độ để in. JSON giữ cấu trúc và độ tin cậy. CSV và TXT ghi sự kiện theo giây. Chord Sheet là trang HTML cục bộ in được bằng Ctrl+P. Phần nghe thử, stem âm thanh và voicing tự động không phải bản chép chính xác mọi nốt trong bản phối.

## Dữ liệu và tài nguyên

Tùy chọn giao diện gồm ngôn ngữ, chế độ kính, kiểu sóng, trạng thái thanh bên, lần chạy đầu tiên đơn vị thước, bám lưới, tự cuộn, chế độ tách, model và mã bài gần nhất được lưu riêng trong `interface.json` bên cạnh thư viện. Thay đổi giao diện không làm mất chỉnh sửa hợp âm.

- Dữ liệu nằm trong `%LOCALAPPDATA%\Harmonia`. SQLite lưu đường dẫn, lịch sử, phân tích gốc và sửa đổi. `harmonia.log` có xoay vòng, lỗi có thể chứa đường dẫn cục bộ. Không gửi nhạc hay log lên dịch vụ ngoài.
- `projects-v1` lưu lưới nhịp riêng từng bài trong `grid.json`, cùng PCM, dạng sóng, lần tách gần nhất, bản sạch và kết quả cảm âm theo nội dung bài. Khi đổi tệp hoặc chưa có kết quả khớp, ứng dụng cần xử lý lại. Xóa bài khỏi thư viện để dọn bộ nhớ đệm của bài. `Recordings` chứa bản thu hệ thống đã lưu. `Transfers` chứa các tệp kéo sang DAW. Giữ các tệp này khi dự án còn tham chiếu tới chúng.
- PCM stereo 44,1 kHz dùng bộ nhớ ánh xạ tệp, khoảng 20,2 MiB/phút. Mỗi stem, bản sạch và kênh trung gian dùng thêm khoảng từng ấy. Chừa vài GB dung lượng tạm cho bài dài. Đóng ứng dụng sẽ dọn tệp tạm của phiên. Dữ liệu trong bộ nhớ đệm vẫn chiếm dung lượng ổ đĩa. Nếu máy bị tắt đột ngột, tệp phiên có thể còn lại.
- Model chạy ngoại tuyến sau khi cài. Lần chạy CUDA đầu có thể mất gần một phút. Cấu hình bộ cấp phát CUDA của ONNX Runtime giới hạn vùng nhớ chính 1,5 GiB, không giới hạn mọi bộ đệm của driver. UVR dùng tiến trình riêng và xử lý theo khối chồng lấn. Khi chạy CUDA gặp lỗi, Harmonia thử lại trên CPU. Có thể mất thời gian lúc nạp trọng số lớn.
- Nếu báo lỗi âm thanh, kiểm tra thiết bị phát mặc định có hỗ trợ stereo 44,1 kHz và không bị DAW giữ độc quyền. Nếu không đọc được tệp, thử xuất WAV PCM. Bản Windows không dùng FFmpeg đi kèm.

## Độ chính xác đã đo

Thử Balanced trên CPU, các WAV tạo từ danh sách nốt MIDI độc lập với mẫu nhận diện. Điểm là phần thời lượng có đúng toàn bộ ký hiệu gồm chất hợp âm và bass đảo. Sai lệch là trung bình tuyệt đối trên các mốc ghép một-một trong cửa sổ ±250 ms.

| WAV | BPM thật / đo | Khớp ký hiệu | Mốc ghép / chuẩn | Sai lệch |
|---|---:|---:|---:|---:|
| Triads | 120 / 120 | 98,44% | 7 / 7 | 35,7 ms |
| Color | 96 / 96 | 98,50% | 11 / 11 | 40,9 ms |
| Quick | 138 / 138 | 97,09% | 7 / 7 | 28,9 ms |

**Bản thu nhạc cụ thật.** Dùng [GuitarSet 1.1.0](https://zenodo.org/records/3371780) của Xi và cộng sự, bản mono microphone, chỉ lấy phần comp. Dùng 30 bài đầu theo thứ tự ZIP để phát triển, rồi đo trên 30 bài tiếp theo, 946,10 giây. Đọc nhãn chord thứ nhất trong JAMS, tức hợp âm hướng dẫn, có thể khác những gì người chơi thực sự bấm. Tệp ZIP tải về bị thiếu phần cuối. Đã kiểm tra kích thước và CRC từng WAV sử dụng, kiểm tra MD5 của toàn bộ tệp chú thích. Không kèm dữ liệu GuitarSet trong bản phát hành.

- Khớp nốt gốc **73,04%** thời lượng, khớp nốt gốc và nhóm có hoặc không có quãng ba thứ **64,43%**. Đây là phép quy nhóm riêng, gộp hợp âm mở rộng và bỏ qua đảo. Không tương đương điểm khớp toàn ký hiệu của WAV tổng hợp hay thước đo chuẩn mir_eval.
- Ghép được **265/344** mốc tham chiếu từ **520** mốc dự đoán ở ngưỡng ±250 ms. Trung bình sai lệch **85,86 ms** chỉ tính trên 265 mốc đã ghép. Có cả chuyển hợp âm thừa lẫn bỏ sót. Chi tiết từng tệp có trong `tests/results-guitarset.txt` ở gói mã nguồn.
- Các số này chưa cho biết độ chính xác trên bài hát thương mại nhiều lớp. Giọng trưởng/thứ, chuyển giọng, số chỉ nhịp, phân đoạn, bass và melody là ước lượng. Đoạn được tìm theo nhóm bốn ô, độ lặp và cường độ. Phách có thể bị đếm gấp đôi hoặc một nửa. Nhịp tự nhận diện gồm 3/4, 4/4 và các mẫu 5/4, 6/8, 7/8 có trọng âm rõ. Điểm tin cậy là chỉ báo tương đối, chưa hiệu chuẩn thành xác suất. Vạch xanh/cam dưới timeline thể hiện điểm theo hợp âm.
- Đã đọc ngược MIDI để đối chiếu nốt và thời gian. Đã nhập thử bản phối 3 lớp vào Piano roll trong FL Studio 2026. Đầu vào mic đã kiểm tra bằng giọng mô phỏng, chưa thử mic vật lý. Không có kết luận về độ chính xác nhận diện lời, giọng hát hay mọi thể loại nhạc.

## Cài từ mã nguồn hoặc bổ sung model

Gói Windows chạy ngoại tuyến trên CPU sau khi giải nén. Bản 2.7 dùng thư mục portable để tránh giải nén lại lúc mở ứng dụng. Có thể dùng chung thư viện 2.6. Ứng dụng ưu tiên nmp.onnx ở thư mục model của người dùng nếu có, rồi mới dùng worker/models/nmp.onnx trong thư mục đã giải nén.

**Cài đặt → Cache âm thanh và sóng** có các mức từ 512 MiB đến 16 GiB, mặc định 4 GiB. Khi vượt hạn mức, ứng dụng dọn bản trộn PCM và dữ liệu sóng của bài lâu chưa mở trước. Dữ liệu của bài đang mở có thể vượt mức trong phiên. Hạn mức không áp dụng cho bản gốc, tệp xuất, model, stem đã lưu, chỉnh sửa hoặc mốc đồng bộ.

Để tự biên dịch, cài Rust stable x64 MSVC, Node.js 22.12 trở lên với npm, Windows SDK và Visual Studio Build Tools với Desktop development with C++. Xem [hướng dẫn dựng bản Windows](src-tauri/README.md). Script kiểm tra Rust DSP, dựng giao diện và đóng gói worker. Dùng `.\install.ps1 -Legacy` nếu cần chạy giao diện pywebview cũ để đối chiếu.

Để cài thêm UVR, CUDA hoặc Demucs, lấy mã nguồn từ kho này hoặc giải nén gói mã nguồn trong Releases rồi mở PowerShell tại thư mục chứa install.ps1. Script dùng uv và Python 3.12 x64. Nếu thiếu uv, script gọi winget. Cần mạng trong lúc cài phụ thuộc và tải checkpoint Demucs.

```powershell
.\install.ps1 -UVR
.\install.ps1 -UVR -CpuOnly
.\install.ps1 -Cuda
.\install.ps1 -Demucs
.\install.ps1
.\install.ps1 -Build
```

Mỗi dòng là một lựa chọn riêng. Với UVR chọn một trong hai dòng đầu. Dòng đầu tự chọn bản CUDA nếu tìm thấy nvidia-smi. Dòng thứ hai dành cho CPU. Các thư viện nằm trong `%LOCALAPPDATA%\Harmonia\uvr`, trọng số tải khi dùng lần đầu vào `%LOCALAPPDATA%\Harmonia\models`. Nếu nâng từ 2.4, chạy lại lệnh UVR để bổ sung thư viện SCNet-XL và EXP. Bộ xử lý của Harmonia chạy độc lập với ứng dụng UVR5/6. Dòng không tham số dựng và chạy bản Tauri. Dòng cuối chỉ dựng vào `Downloads\Harmonia-3.0.3` hoặc đường dẫn riêng trong `$env:HARMONIA_DIST`. CUDA tăng tốc Basic Pitch nếu driver tương thích. Script Demucs cài TorchAudio 2.8 bản CPU trên Windows, worker có thể dùng CUDA nếu thay bằng cặp PyTorch và TorchAudio hỗ trợ CUDA cùng phiên bản. Script tải Basic Pitch từ phiên bản cố định và kiểm tra mã SHA-256 khi chưa có `model/nmp.onnx`.

Sau khi cài môi trường nguồn, có thể chạy từ thư mục gốc dự án. Mỗi lần đo hiệu năng cần một thư mục kết quả mới. Bài đo giao diện dùng Basic Pitch CUDA và SCNet đã cài.

```powershell
$py = "$env:LOCALAPPDATA\Harmonia\dev\Scripts\python.exe"
& $py -m pytest -q
& $py -m tests.benchmark
& $py -m tests.performance "$env:TEMP\Harmonia-waves" waves
& $py -m tests.performance "$env:TEMP\Harmonia-perf"
& $py -m tests.model_smoke bs xl drumsep scnet
& $py -m tests.ui_smoke "$env:TEMP\Harmonia-ui-test"
& $py -m tests.ui_midi "$env:TEMP\Harmonia-midi-test"
& $py -m tests.ui_frame "$env:TEMP\Harmonia-frame-test"
& $py -m tests.ui_native "$env:TEMP\Harmonia-native-test"
& $py -m tests.ui_optics "$env:TEMP\Harmonia-optics-test"
& $py -m tests.ui_studio "$env:TEMP\Harmonia-studio-test"
& $py -m tests.guitarset "D:\GuitarSet" 30
```

Để thử trực tiếp bản Tauri, chạy `node frontend/desktop-check.mjs "$env:USERPROFILE\Downloads\Harmonia-3.0.3\Harmonia.exe"` sau khi dựng. Lệnh tạo thư viện tạm, phát bài tập ở mức âm lượng 0, tách bốn stem và lưu ảnh trong thư mục tạm hiện ở đầu kết quả.

Các bài `tests.ui_*` và lệnh `main.py` bên dưới dành cho giao diện pywebview cũ. Các bài kiểm thử giao diện cần một phiên Windows đang mở khóa. Dùng thư mục tạm riêng cho từng lần chạy và chạy lần lượt các bài. Micrô trong các bài thử là micrô mô phỏng.

- Dùng `$env:STUDIO_PRODUCER="all"` với `& $py main.py --studio-check <thư-mục-mới>` để chạy bài thử UVR, trình phát thu gọn, MIDI, FL Pack và bộ nhớ đệm. Sau đó chạy `Remove-Item Env:STUDIO_PRODUCER` trước bài thử tiếp theo.
- Sau khi cài UVR, đặt `$env:STUDIO_PLAYLIST="extended"` rồi chạy `& $py -m tests.ui_studio "$env:TEMP\Harmonia-playlist-test"` trong thư mục thử mới. Có thể thay bằng `quick` hoặc `standard`. Dùng `Remove-Item Env:STUDIO_PLAYLIST` trước khi chạy bài kiểm tra cũ. Xem [kết quả 2.4](tests/results-windows-2.4.md).
- `tests.ui_studio` chạy thử ba kiểu sóng, tua, lặp, cảm âm và đọc lại MIDI của bốn stem với bài mẫu. Dùng thư mục mới cho từng lần chạy. Đặt `STUDIO_CUDA=1` hoặc `STUDIO_DEMUCS=1` trước khi chạy để kiểm tra mô-đun tương ứng đã cài. Mã nguồn hỗ trợ `& $py main.py --studio-check <thư-mục-mới>`. Xem [kết quả 2.3](tests/results-windows-2.3.md).
- `tests.ui_native` đổi màu cửa sổ đặt phía sau Harmonia để kiểm tra độ trong suốt thực tế. Bật hiệu ứng trong suốt, dùng giao diện tương phản thông thường và giữ cửa sổ thử nghiệm hiển thị trọn vẹn. Bài thử ghi kết quả vào `ui.txt` và ảnh PNG.
- `tests.ui_optics` so sánh lưới sáng tối trước và sau khi áp dụng thấu kính trong WebView2, đo riêng phần viền và phần giữa. Bài thử còn kiểm tra chuyển thẻ, nút kéo, hộp chỉnh tốc độ và bố cục 940 × 650.

Bài GuitarSet cần annotation.zip và audio_mono-mic.zip gốc. Kiểm thử codec riêng trong tests/formats.py cần PyAV 16.0.1 đi kèm môi trường ứng dụng. Chạy `& $py main.py --self-check` để tạo selfcheck.json ở thư mục dữ liệu ứng dụng, kiểm tra WebView2, Basic Pitch, MIDI và các mô-đun đã cài.

## Kiến trúc và giấy phép

- microphone.py quản lý phiên thu. transcribe.py trích nốt đa âm và đơn âm. clip.py phát thử và ghi tệp .mid. Các kết quả chuyển nốt từ tệp có bộ nhớ đệm riêng, giữ lại dữ liệu hợp âm đã sửa của phiên bản trước.

- native/src chứa thư viện Rust PyO3. Symphonia giải mã, realfft và Rayon tính phổ, hound ghi WAV, cpal xử lý WASAPI. Mỗi cửa sổ sóng dùng chung dữ liệu mức 64, 256, 1024 và 4096 mẫu, nén LZ4 và kiểm tra CRC. Khi cần, ứng dụng dùng miniaudio, Windows Media Foundation, PyAV, SoundFile và PyAudioWPatch.
- offline.py đưa phân tích nặng sang tiến trình con. Các worker kết thúc khi hoàn tất tác vụ. SCNet ONNX hỗ trợ CUDA, CPU và DirectML khi môi trường có provider tương ứng. Các model .ckpt tiếp tục dùng môi trường PyTorch riêng. Dữ liệu ghi âm có nốt lấy đà trước phách đầu tự tắt căn ô 1 để giữ trọn giai điệu.
- inference.py và network.py tách lớp chạy model. [Basic Pitch](https://github.com/spotify/basic-pitch/tree/9991303bba609a3b93089d13ec80d1d495083596) là mạng nhận diện nốt đa âm, có CQT trong graph. Adapter trả về 88 nốt ở 20 khung/giây. Thay adapter theo cùng quy ước để đổi model. recognition.py phối hợp đặc trưng phổ, bass, giọng và giải mã Viterbi. theory.py, analysis.py xử lý nhạc lý, cấu trúc và sửa đổi.
- playback.py ưu tiên bộ phát Rust với hàng đợi rtrb và đồng hồ mẫu chung. PortAudio qua sounddevice là phương án dự phòng. Thay đổi cao độ và tốc độ dùng [Signalsmith Stretch](https://github.com/Signalsmith-Audio/signalsmith-stretch). stems.py và demix.py chạy tách phổ hoặc [Hybrid Demucs](https://docs.pytorch.org/audio/main/generated/torchaudio.pipelines.HDEMUCS_HIGH_MUSDB_PLUS.html) qua tiến trình độc lập.
- separation.py điều phối uvr_worker.py và cleanup.py. Môi trường phụ cài [audio-separator](https://github.com/nomadkaraoke/python-audio-separator) 0.49.1. SCNet và Mega 53 dùng ONNX Runtime với [bản xuất ONNX bổ sung](https://github.com/tucktuckg00se/intersect-stem-models/releases). Trọng số được kiểm tra SHA-256, tải riêng và không kèm theo EXE hoặc gói mã nguồn. Điều khoản từng model có thể khác giấy phép của thư viện.
- catalog.py dò model. ensemble.py trộn tín hiệu và phổ. tools/extensions.py lấy mã bổ sung cho SCNet-XL và EXP theo phiên bản cố định. producer.py tạo gói và tệp kéo. midi_tools.py xử lý nhịp và nốt. project_cache.py lưu dữ liệu đã xử lý.
- export.py viết MIDI bằng Mido và XML bằng thư viện chuẩn. database.py quản lý SQLite. service.py điều phối tác vụ nền.
- `src-tauri/` điều khiển cửa sổ, kéo thả tệp và kết nối `worker.py` qua đường ống cục bộ. React quản lý các nút điều khiển trên WebView2. Các mô-đun trong `ui/` tiếp tục vẽ sóng, lưới phách và piano roll.
- Bản cũ trong main.py và harmonia/native.py dùng pywebview để tạo cửa sổ WinForms không khung. WebView2 hiển thị HTML, CSS và JS nội bộ trong ui/ trên nền trong suốt. Desktop Window Manager (DWM) của Windows xử lý lớp nền phía sau qua chính sách hiệu ứng cửa sổ (blur hoặc Acrylic).
- Spotify Basic Pitch, bản 0.4.0, Apache-2.0, model gốc SHA-256 `2c3c1d144bfa61ad236e92e169c13535c880469a12a047d4e73451f2c059a0ec`. ONNX Runtime MIT. NumPy, SciPy, pywebview, WebView2 SDK theo giấy phép BSD tương ứng. miniaudio, Mido, sounddevice, Signalsmith Stretch và python-stretch dùng MIT hoặc giấy phép cho phép tương đương. Các văn bản gốc đi kèm trong ThirdParty.zip.
- Thư viện NVIDIA theo điều khoản NVIDIA, không đóng gói vào EXE. PyTorch và TorchAudio dùng giấy phép BSD. Mã [Demucs](https://github.com/facebookresearch/demucs) theo MIT. Trọng số HDEMUCS_HIGH_MUSDB_PLUS lấy riêng từ kho TorchAudio, không phân phối trong EXE hoặc ZIP. Không suy diễn quyền thương mại cho bản thu, dữ liệu huấn luyện hay trọng số từ giấy phép mã nguồn. Kiểm tra điều khoản nguồn trước khi phân phối lại.
