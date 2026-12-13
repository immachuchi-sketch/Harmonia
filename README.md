# Harmonia 2.3.0 cho Windows x64

Phân tích hợp âm, cảm âm từ tệp hoặc mic và đưa nốt MIDI vào FL Studio. Giao diện Liquid Glass có tiếng Việt và tiếng Anh. Bản EXE mang sẵn model Basic Pitch và bộ xử lý CPU. Cần Microsoft Edge WebView2 Runtime và bộ giải mã đa phương tiện của Windows. Bản dựng cá nhân này chưa ký số.

[Tải cho Windows x64 · Download](https://github.com/immachuchi-sketch/Harmonia/releases/download/v2.3.0/Harmonia.exe) · [Bản phát hành](https://github.com/immachuchi-sketch/Harmonia/releases/tag/v2.3.0) · [MIDI mẫu](examples/Mua-qua-hien-96BPM.mid)

![Harmonia trên Windows với dạng sóng, hợp âm và piano roll](docs/Harmonia.png)

## English quick start

Open **Harmonia.exe** on Windows 11 x64 with WebView2. The app opens in Vietnamese. Click **VI** at the bottom of the library or choose **Cài đặt → Ngôn ngữ → English → Lưu**. In a small window, use the sidebar icon at the upper left first. The app remembers the language and the last track locally.

**Window and glass.** Drag the 38 px top bar to move the window or double-click it to maximize or restore. Drag an edge or corner to resize. In **Settings → Glass mode**, preview **Liquid Glass** or **Monochrome Studio** and click **Save**. Closing without saving restores the previous mode. Windows blurs the live desktop behind the window. WebView2 can bend and magnify content drawn inside Harmonia, such as the waveform beneath the playback handle. The app uses a solid backdrop when system transparency is disabled or high contrast is active.

**Read the waveform.** Choose **Settings → Waveform style**. **Off** draws a silver peak envelope with RMS shading. **Color map** uses the spectral centroid of each time slice, from coral for bass through warm white to mint for treble. **Multiband** layers the three filtered bands. The preview, timeline, transport and stem rows update together.

**Transcribe one instrument.** In **Stems**, separate the audio and choose **Analyze stem**. Check the source above the timeline. Audition the resulting notes with **MIDI preview**, then use **Save MIDI**. The source picker returns to **Full Mix**. Stem edits are temporary. Save the MIDI before leaving the track. **Drum hits** estimates kick, snare and closed hi-hat for General MIDI channel 10.

**Listen and edit.** Drop an audio file or click **Open audio**. An empty library opens a 30-second practice track paused on first launch. Press **Space** to play, click the waveform to seek, drag across it to loop and use the mouse wheel to zoom. Use the arrow keys to step between chords, **E** to edit, **L** for loop settings and **Ctrl+Z** to undo.

**Playback controls.** Drag the playback or volume handle for a magnified view. Click **Speed**, **Pitch** or **Transpose** to open a slider. Drag or use the arrow keys. Choose **Apply** or press **Enter** on the slider to confirm. **Esc** cancels. **Reset** selects 1× speed or zero semitones for confirmation. Speed and pitch affect monitoring. Transpose changes the displayed and exported notes.

**Export to a DAW.** In the piano roll, select **Audio → MIDI** for polyphonic material, **Hum → MIDI** for a single vocal line or **Arrangement** for chord, bass and melody layers. Click **MIDI preview** to audition the selected notes and **Save MIDI** or **Ctrl+S** to write a `.mid` file. Drag it into an instrument’s piano roll in FL Studio and check the project tempo. The included example uses 96 BPM. Use **…** for multitrack MIDI, MusicXML, printable chord sheets, JSON, CSV or TXT.

**Record a melody.** Choose **Record voice** and select your input. Press **Start recording**, hum one note at a time and press **Stop and convert**. Processing runs locally. The take is temporary and limited to five minutes. Save MIDI before changing tracks or quitting. The Windows executable is unsigned.

## Bắt đầu

1. Mở **Harmonia.exe**. Bấm **VI** ở cuối thư viện hoặc vào **Cài đặt → Ngôn ngữ** để đổi ngôn ngữ. Nếu thư viện đang ẩn, bấm biểu tượng thanh bên ở góc trên bên trái.
2. Kéo một bài vào cửa sổ hoặc chọn **Mở tệp nhạc**. Dùng WAV, FLAC, MP3, OGG Vorbis hoặc M4A AAC không DRM. Trên Windows N cần Media Feature Pack cho M4A. Mỗi tệp dài từ 0,45 giây đến 60 phút.
3. Khi mở lần đầu với thư viện trống, **Mưa qua hiên** tự mở ở trạng thái tạm dừng. Từ lần sau, Harmonia mở lại bài gần nhất. Ứng dụng tự tổng hợp một bản nhạc luyện tập dài 30 giây và chạy cùng bộ phân tích với mọi tệp khác. Không nạp đáp án vào giao diện.
4. Bấm **Space** để phát hoặc tạm dừng. Bấm ← hoặc → để chuyển hợp âm. Nhấp waveform để tua, lăn chuột để phóng, kéo ngang để lặp. Nút lặp cho phép nhập mốc A và B hoặc tắt lặp. Tua ra ngoài vùng lặp cũng tắt lặp.
5. Chọn **Lưu MIDI** hoặc nhấn **Ctrl+S** để lưu nguồn nốt đang chọn trong Piano roll. Nút **…** mở các tùy chọn xuất khác. Thư mục Downloads thường cho phép ghi tệp khi chính sách Windows giới hạn quyền ghi vào Documents. Tệp gốc không bị sửa.

Phân tích chạy nền trên tệp, sau đó dòng hợp âm và piano roll bám theo thời gian phát. Với mic, ứng dụng nhận dạng sau khi bạn dừng bản thu. Khi đổi bài, tác vụ mới cần hoàn tất trước khi có thể phát bài đó. **Tạm dừng** và **Hủy** được xử lý tại ranh giới từng khối, có thể trễ trong lúc mở model hoặc xử lý một khối Demucs.

## Dạng sóng và cảm âm từng stem

Vào **Cài đặt → Kiểu sóng nhạc**. Xem trước trên bài hiện tại, chọn kiểu hiển thị rồi bấm **Lưu**. Đóng hộp thoại để hủy thay đổi.

| Kiểu | Dữ liệu hiển thị |
| --- | --- |
| Off | Đỉnh sóng màu bạc và lớp năng lượng RMS ở giữa. |
| Color map | Mặc định. Trọng tâm phổ FFT của mỗi cột quyết định màu từ đỏ san hô qua vàng kem đến xanh bạc hà. |
| Multiband | Ba lớp trầm, trung và cao với tần số phân chia 180 Hz và 3.200 Hz. |

Dạng sóng lấy cảm hứng từ cách hiển thị của FL Studio. Màu được tính từ âm thanh bằng thuật toán riêng của Harmonia và thay đổi theo từng bản thu.

![Bốn kênh sau khi tách nhanh bằng DSP](docs/Stems.png)

1. Mở **Stem** và chọn **Tách nhanh bằng DSP** hoặc **Tách bằng Hybrid Demucs** nếu đã cài. Nhấp vào sóng ở từng hàng để tua, kéo để lặp.
2. Bấm **Cảm âm** cạnh kênh cần lấy. Harmonia phân tích tín hiệu của riêng kênh đó bằng Basic Pitch, giữ nhịp của bài. Xem hợp âm và nốt, rồi bấm **Nghe MIDI**. Với trống, **Nhịp trống** ước lượng kick, snare và hi-hat đóng theo General MIDI kênh 10. Chọn **Audio → MIDI** nếu cần xem kết quả cao độ.
3. Bấm **Lưu MIDI** hoặc **Ctrl+S** và kéo tệp vào FL Studio. Chọn **Toàn bài** trên thanh phía trên dạng sóng để trở lại bản gốc. Thay đổi trên từng stem chỉ giữ trong phiên mở bài, nên lưu tệp trước khi đổi bài hoặc thoát.

## Cửa sổ Liquid Glass

Kéo vùng trống trên thanh trên cùng, cao 38 px, để di chuyển cửa sổ. Nhấp đúp để phóng to hoặc khôi phục. Kéo cạnh hoặc góc để thay đổi kích thước. Ba nút bên phải lần lượt dùng để thu nhỏ, phóng to hoặc khôi phục, và đóng. Ở giữa thanh là thông tin nguồn âm thanh và bộ phân tích.

Vào **Cài đặt → Chế độ kính** để xem trước **Liquid Glass (Trong suốt)** (mặc định) hoặc **Studio (Trắng / Đen)**. Nếu hình nền sáng hoặc nhiều chi tiết, thử nền Studio để dễ đọc tên hợp âm. Bấm **Lưu** để giữ lựa chọn cho lần sau. Đóng hộp thoại mà không lưu sẽ khôi phục chế độ ban đầu.

Windows làm mờ hình nền và các cửa sổ phía sau Harmonia. WebView2 tạo hiệu ứng khúc xạ ở viền kính và phóng đại phần nội dung bên trong Harmonia, chẳng hạn dạng sóng dưới nút tua. Bộ lọc này chỉ xử lý hình ảnh do ứng dụng vẽ. Hiệu ứng nền và góc cửa sổ phụ thuộc vào phiên bản Windows. Tắt hiệu ứng trong suốt của hệ thống hoặc bật độ tương phản cao để dùng nền đặc. Giảm chuyển động trong hệ thống giúp bỏ hiệu ứng trượt giữa các thẻ.

## Từ âm thanh sang MIDI

**Tệp nhạc.** Ở chế độ Cân bằng hoặc Độ chính xác cao, kéo thả một bài là đủ để chạy cảm âm đa âm. Nguồn **Audio → MIDI** trả về nốt, thời gian và lực nhấn ước lượng bằng Basic Pitch. Chế độ Nhanh và bài luyện tập mở sẵn ở **Bản phối**. Chọn **Audio → MIDI** trong Piano roll để chạy riêng phần nhận nốt khi cần.

**Bản phối.** Các lớp hợp âm, bass và giai điệu dùng ba sắc độ trắng, xám và bạc. Nhấp tên từng lớp để bật hoặc tắt. Muốn lấy riêng giai điệu, tắt Hợp âm và Bass trước khi lưu. Nút **Nghe MIDI** phát tiếng tổng hợp từ các nốt được chọn. Dùng **Nghe âm gốc** để đối chiếu tại cùng vị trí. Với một piano hoặc guitar, nên thử Audio → MIDI trước. Với bản thu nhiều nhạc cụ, các nốt có thể lẫn nhau hoặc bị thiếu.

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
- **Stem** có tách nhanh bằng DSP và tùy chọn Hybrid Demucs. DSP dùng mặt nạ hòa âm, bộ gõ, dải thấp và tín hiệu giữa stereo, có thể lẫn giọng và nhạc cụ. Với Demucs, chờ xử lý xong, dùng S để nghe riêng và M để tắt từng kênh. Có thể chọn **Phân tích lại từ bass và nhạc cụ**, thay chuỗi hợp âm và bass, giữ tempo, giai điệu và các đoạn. Bốn stem là dữ liệu tạm của lần mở bài.

## Xuất cho DAW

**FL Studio.** Mở Piano roll của một nhạc cụ có tiếng, kéo tệp `.mid` vào hoặc dùng **Ctrl+M**. Chọn các kênh muốn nhập. Kiểm tra BPM của dự án để khớp tốc độ với bản thu. Trong lần thử với FL Studio 2026, Piano roll nhận nốt và lực nhấn nhưng vẫn giữ BPM đang đặt trong dự án. Đặt 96 BPM nếu thử bài Mưa qua hiên. Xem [hướng dẫn nhập MIDI của Image-Line](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/automation_midiimport.htm).

**Lưu MIDI** ghi nốt từ nguồn đang xem trên Piano roll. Một lớp dùng SMF loại 0. Nhiều lớp dùng SMF loại 1 và tách kênh. Tất cả dùng 960 tick trên nốt đen. File giữ thời gian thực của nốt, cả khoảng lặng đầu bản thu. Lệnh này không thay đổi nhạc cụ đang chọn bằng Program Change.

**… → MIDI** mở bộ xuất bản phối ban đầu, dùng SMF loại 1. Track đầu chứa tempo, số chỉ nhịp và marker. Chọn Chords, Bass và Melody độc lập. Các track nhạc dùng cặp note_on và note_off theo mốc giây của từng sự kiện, kênh riêng và chương trình GM. Kéo tệp .mid vào DAW, cho phép nhập tempo và tách theo track nếu DAW hỏi. Bản MIDI dựa trên một tempo chung. Bài rubato vẫn giữ khoảng cách sự kiện theo giây, không có bản đồ tempo biến thiên. Đổi tốc độ nghe không thay đổi nhịp MIDI.

MusicXML chia ô theo số chỉ nhịp từ đầu tệp, nối nốt vượt vạch ô, có thể cần chỉnh chính tả nốt, lấy đà và trường độ để in. JSON giữ cấu trúc và độ tin cậy. CSV và TXT ghi sự kiện theo giây. Chord Sheet là trang HTML cục bộ in được bằng Ctrl+P. Phần nghe thử, stem âm thanh và voicing tự động không phải bản chép chính xác mọi nốt trong bản phối.

## Dữ liệu và tài nguyên

Tùy chọn giao diện gồm ngôn ngữ, chế độ kính, kiểu sóng, trạng thái thanh bên, lần chạy đầu tiên và mã bài gần nhất được lưu riêng trong `interface.json` bên cạnh thư viện. Thay đổi giao diện không làm mất chỉnh sửa hợp âm.

- Dữ liệu nằm trong `%LOCALAPPDATA%\Harmonia`. SQLite lưu đường dẫn, lịch sử, phân tích gốc và sửa đổi. `harmonia.log` có xoay vòng, lỗi có thể chứa đường dẫn cục bộ. Không gửi nhạc hay log lên dịch vụ ngoài.
- PCM stereo 44,1 kHz dùng bộ nhớ ánh xạ tệp, khoảng 20,2 MiB/phút. Bốn stem cần thêm khoảng 81 MiB/phút và bước phân tích lại cần thêm một bản phối tạm. Đóng ứng dụng bình thường sẽ dọn thư mục phiên. Nếu máy bị tắt đột ngột, tệp phiên có thể còn lại.
- Model chạy ngoại tuyến sau khi cài. Lần chạy CUDA đầu có thể mất gần một phút. Cấu hình bộ cấp phát CUDA của ONNX Runtime giới hạn vùng nhớ chính 1,5 GiB, không giới hạn mọi bộ đệm của driver. Bộ tách AI xử lý các đoạn 6 giây với 0,5 giây chồng lấn.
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

Bản EXE có thể chạy độc lập trên CPU. Để cài thêm CUDA hoặc Demucs, lấy mã nguồn từ kho này hoặc giải nén gói mã nguồn trong Releases rồi mở PowerShell tại thư mục chứa install.ps1. Script dùng uv và Python 3.12 x64. Nếu thiếu uv, script gọi winget. Cần mạng trong lúc cài phụ thuộc và tải checkpoint Demucs.

```powershell
.\install.ps1 -Cuda
.\install.ps1 -Demucs
.\install.ps1
.\install.ps1 -Build
```

Mỗi dòng là một lựa chọn riêng. Hai dòng đầu tạo các môi trường phụ trong LocalAppData, tổng dung lượng có thể lên đến vài GB. Dòng thứ ba cài và chạy mã nguồn. Dòng cuối dựng EXE và gói giấy phép vào Downloads\Harmonia. CUDA tăng tốc Basic Pitch nếu driver tương thích. Script Demucs cài TorchAudio 2.8 bản CPU trên Windows, worker có thể dùng CUDA nếu thay bằng cặp PyTorch và TorchAudio hỗ trợ CUDA cùng phiên bản. Model Basic Pitch có sẵn ở model\nmp.onnx, script tái tải từ bản cố định nếu bị thiếu.

Sau khi cài môi trường nguồn, có thể chạy từ thư mục gốc dự án.

```powershell
$py = "$env:LOCALAPPDATA\Harmonia\dev\Scripts\python.exe"
& $py -m pytest -q
& $py -m tests.benchmark
& $py -m tests.ui_smoke "$env:TEMP\Harmonia-ui-test"
& $py -m tests.ui_midi "$env:TEMP\Harmonia-midi-test"
& $py -m tests.ui_frame "$env:TEMP\Harmonia-frame-test"
& $py -m tests.ui_native "$env:TEMP\Harmonia-native-test"
& $py -m tests.ui_optics "$env:TEMP\Harmonia-optics-test"
& $py -m tests.ui_studio "$env:TEMP\Harmonia-studio-test"
& $py -m tests.guitarset "D:\GuitarSet" 30
```

Các bài kiểm thử giao diện cần một phiên Windows đang mở khóa. Dùng thư mục tạm riêng cho từng lần chạy và chạy lần lượt các bài. Micrô trong các bài thử là micrô mô phỏng.

- `tests.ui_studio` chạy thử ba kiểu sóng, tua, lặp, cảm âm và đọc lại MIDI của bốn stem với bài mẫu. Dùng thư mục mới cho từng lần chạy. Đặt `STUDIO_CUDA=1` hoặc `STUDIO_DEMUCS=1` trước khi chạy để kiểm tra mô-đun tương ứng đã cài. Bản đóng gói hỗ trợ `Harmonia.exe --studio-check <thư-mục-mới>`. Xem [kết quả 2.3](tests/results-windows-2.3.md).
- `tests.ui_native` đổi màu cửa sổ đặt phía sau Harmonia để kiểm tra độ trong suốt thực tế. Bật hiệu ứng trong suốt, dùng giao diện tương phản thông thường và giữ cửa sổ thử nghiệm hiển thị trọn vẹn. Bài thử ghi kết quả vào `ui.txt` và ảnh PNG.
- `tests.ui_optics` so sánh lưới sáng tối trước và sau khi áp dụng thấu kính trong WebView2, đo riêng phần viền và phần giữa. Bài thử còn kiểm tra chuyển thẻ, nút kéo, hộp chỉnh tốc độ và bố cục 940 × 650.

Bài cuối cần annotation.zip và audio_mono-mic.zip gốc. Kiểm thử codec riêng trong tests/formats.py cần PyAV 16.0.1 chỉ trong môi trường thử. Chạy `Harmonia.exe --self-check` để tạo selfcheck.json ở thư mục dữ liệu ứng dụng, kiểm tra WebView2, Basic Pitch, MIDI và các mô-đun đã cài.

## Kiến trúc và giấy phép

- microphone.py quản lý phiên thu. transcribe.py trích nốt đa âm và đơn âm. clip.py phát thử và ghi tệp .mid. Các kết quả chuyển nốt từ tệp có bộ nhớ đệm riêng, giữ lại dữ liệu hợp âm đã sửa của phiên bản trước.

- harmonia/audio.py và mf.py giải mã bằng miniaudio và Windows Media Foundation. dsp.py tính đỉnh phổ nội suy, chroma, trầm, onset và nhịp.
- inference.py và network.py tách lớp chạy model. [Basic Pitch](https://github.com/spotify/basic-pitch/tree/9991303bba609a3b93089d13ec80d1d495083596) là mạng nhận diện nốt đa âm, có CQT trong graph. Adapter trả về 88 nốt ở 20 khung/giây. Thay adapter theo cùng quy ước để đổi model. recognition.py phối hợp đặc trưng phổ, bass, giọng và giải mã Viterbi. theory.py, analysis.py xử lý nhạc lý, cấu trúc và sửa đổi.
- playback.py dùng PortAudio qua sounddevice và [Signalsmith Stretch](https://github.com/Signalsmith-Audio/signalsmith-stretch). stems.py và demix.py chạy tách phổ hoặc [Hybrid Demucs](https://docs.pytorch.org/audio/main/generated/torchaudio.pipelines.HDEMUCS_HIGH_MUSDB_PLUS.html) qua tiến trình độc lập.
- export.py viết MIDI bằng Mido và XML bằng thư viện chuẩn. database.py quản lý SQLite. service.py điều phối tác vụ nền.
- main.py và harmonia/native.py dùng pywebview để tạo cửa sổ WinForms không khung. WebView2 hiển thị HTML, CSS và JS nội bộ trong ui/ trên nền trong suốt. Desktop Window Manager (DWM) của Windows xử lý lớp nền phía sau qua chính sách hiệu ứng cửa sổ (blur hoặc Acrylic).
- Spotify Basic Pitch, bản 0.4.0, Apache-2.0, model gốc SHA-256 `2c3c1d144bfa61ad236e92e169c13535c880469a12a047d4e73451f2c059a0ec`. ONNX Runtime MIT. NumPy, SciPy, pywebview, WebView2 SDK theo giấy phép BSD tương ứng. miniaudio, Mido, sounddevice, Signalsmith Stretch và python-stretch dùng MIT hoặc giấy phép cho phép tương đương. Các văn bản gốc đi kèm trong ThirdParty.zip.
- Thư viện NVIDIA theo điều khoản NVIDIA, không đóng gói vào EXE. PyTorch và TorchAudio dùng giấy phép BSD. Mã [Demucs](https://github.com/facebookresearch/demucs) theo MIT. Trọng số HDEMUCS_HIGH_MUSDB_PLUS lấy riêng từ kho TorchAudio, không phân phối trong EXE hoặc ZIP. Không suy diễn quyền thương mại cho bản thu, dữ liệu huấn luyện hay trọng số từ giấy phép mã nguồn. Kiểm tra điều khoản nguồn trước khi phân phối lại.
