# HISTORY ARCHIVE MASTER V3.0 — Network Edition

Bản local Windows/macOS/Linux, kế thừa engine dựng phim V2. **Chưa kiểm thử API live**: môi trường xây dựng không có DNS ra Internet. Không kèm file phim gốc. Bốn adapter có code; LOC chỉ tìm hồ sơ, Europeana tùy nguồn và cần key. Không vượt chặn mạng, DRM hay quyền truy cập.

## Cài đặt Windows
1. Cài Python 3.10+ từ https://www.python.org/downloads/windows/ (bật launcher py), FFmpeg bằng `winget install --id Gyan.FFmpeg -e` hoặc https://ffmpeg.org/download.html. Mở lại terminal sau cài.
2. Giải nén vào thư mục thường, chạy `SETUP_WINDOWS.bat`. Script tạo venv, cài requests/Pillow, chạy test và chẩn đoán API. Không cần API key cho Commons, IA và LOC.
3. Trong Command Prompt, đặt User-Agent thật, ví dụ `set ARCHIVE_USER_AGENT=MyHistoryResearch/3.0 (contact: YOUR_EMAIL)` thay YOUR_EMAIL bằng email liên hệ. Europeana tùy chọn: `set EUROPEANA_API_KEY=YOUR_KEY`. Đừng gửi key vào chat hoặc lưu vào ZIP.
4. Chạy `SEARCH_DEMO.bat` từ terminal trên hoặc dùng lệnh dưới. Nếu doctor báo DNS, kiểm tra Internet, proxy hợp lệ và DNS của máy; script không thể sửa chính sách mạng ChatGPT. Nếu 403/429, đọc điều khoản và giảm tần suất, không vượt chặn.

## CLI
```bat
.venv\Scripts\python.exe archive_net.py doctor
.venv\Scripts\python.exe engine.py init projects\mexico --srt examples\mexico.srt --topic "Mexico de antano" --place Mexico --year "1896-1960"
.venv\Scripts\python.exe archive_net.py search projects\mexico --providers commons,ia,loc --limit 3
```
Thêm `,europeana` khi có key. Dùng `scenes.json` để sửa truy vấn ES/EN cho từng cảnh; Commons V3 tìm video, IA tìm movies, LOC film-and-videos; tìm ảnh bằng lệnh search cũ của engine.py với `--providers commons`. Search lưu candidates.json, assets.json, search_errors.json và CSV. Mỗi query gọi các nguồn độc lập; nếu một nguồn lỗi, tiếp tục nguồn khác. Không khẳng định nguồn thay thế là cùng một phim nếu chưa đối chiếu.

## Quyền và tải tư liệu thật
Mở source_url, đọc hồ sơ và điều kiện của chính file, xác minh tác giả, niên đại, lãnh thổ phát hành/kiếm tiền, âm thanh và mọi điều kiện CC. Metadata uploader không đủ chứng minh bản quyền. Với asset đủ quyền, điền `license`, `license_url`, `rights_evidence`, `creator`, `review_note` (ghi lý do và điều kiện), đặt `rights_status` thành `APPROVED` và `approved` thành true. Không phê duyệt tài liệu NC/ND, access-restricted, chưa rõ hoặc không được cấp quyền. V3 tách tải để kiểm tra hình ảnh khỏi bước duyệt hình ảnh để dựng.
```bat
.venv\Scripts\python.exe archive_net.py download projects\mexico --ids WC123,IA456
```
Thay ID bằng ID có thật từ assets.json. Tải về originals/, tối đa 500 MiB/file; retry và resume nếu máy chủ hỗ trợ Range + validator (ETag/Last-Modified). File thiếu validator sẽ tải lại; không đảm bảo resume mọi server. Kiểm tra ffprobe và SHA-256; riêng MX4 có SHA-1 đối chiếu hồ sơ. Lỗi được ghi download_errors.json. Tệp gốc không được tự động phục chế. Nếu không có URL file trực tiếp hợp lệ, mở trang gốc để tải hợp pháp và nhập local_path theo V2_README.

## Dựng phim
Sau khi xem phim, điền provenance chính xác, `asset_id`, `visual_review:true`, `match_note`, `clip_in`, `clip_out` trong scenes.json. Đảm bảo clip đủ thời lượng, quyền được duyệt. Render V2 vẫn chặn scene chưa duyệt.
```bat
.venv\Scripts\python.exe engine.py render projects\mexico --audio narration.mp3 --font C:/Windows/Fonts/arial.ttf
```
Output documentary.mp4 + credits_es.md. Lời bình phải có sẵn, âm thanh gốc được bỏ. Không có AI hiểu khung hình hoặc tự chọn clip; ranking chỉ là từ khóa và ngày. Giữ bản gốc, không giả tư liệu AI.

## Ví dụ catalog có thật
`examples/mexico_project` có 4 hồ sơ, tất cả REVIEW. MX4 Jarabe tapatío (1896), 49 giây, 400x300, PDM theo hồ sơ, SHA-1 công bố. Commons ghi cảnh báo thời hạn bản quyền Mexico và thông tin tác giả cần xác minh; không tự động dùng. Nguồn thứ hai là https://archive.org/details/JarabeTapatio, không phải URL dự phòng tự động. Có thể mở trên trình duyệt để kiểm tra.

## Test và giới hạn
4 bài V2 + 7 bài V3 chạy offline (mock API, downloader và ffprobe). Live DNS thất bại khi gọi Commons, chưa kiểm tra các phản hồi API thật hoặc file phim. V3 không có thư viện SQLite dùng chung, AI phân tích hình ảnh, proxy tích hợp hay tự động phê duyệt quyền. FFmpeg render giữ nguyên V2, chưa kiểm thử lại render trên Windows. Xem references/V2_README.md để biết hành vi cũ, references/api_docs.md để biết nguồn API.
