# HISTORY ARCHIVE MASTER V2.0

Bộ Skill + Python CLI chạy trên Windows/macOS/Linux; không cần dịch vụ AI trả phí để chạy mã. Python 3.10+, FFmpeg/ffprobe trong PATH, Pillow (`python -m pip install -r requirements.txt`). Internet cần cho search/download. Không có API key cho Wikimedia/LOC. Đặt ARCHIVE_USER_AGENT thành tên ứng dụng và email liên hệ của bạn theo chính sách API; không ghi bí mật vào project.

## Quick start
Mở terminal trong thư mục này:

```sh
python -m pip install -r requirements.txt
python tests/smoke.py
python engine.py init projects/mexico --srt examples/mexico.srt --topic "México de antaño" --place "Ciudad de México" --year "1896–1960"
python engine.py search projects/mexico
python engine.py export projects/mexico
```
Mở scenes.json và candidates.json. Điều chỉnh năm và query riêng từng scene. Xem từng item source_url và actual media; ghi lại creator, license, license_url, rights_evidence, review_note, provenance, rồi chỉ khi đã giải quyết quyền sử dụng, đặt `rights_status: "APPROVED"` và `approved: true`. Trong scenes.json, điền `asset_id`, `visual_review: true`, `match_note`; video phải điền `clip_in`, `clip_out` (giây thực tế). Không tự đặt APPROVED cho ví dụ nếu chưa kiểm tra. Các trường hợp tài liệu CC BY-SA, quyền chưa rõ hoặc giới hạn theo quốc gia cần xử lý riêng. Không dùng tài liệu NC/ND hoặc bị hạn chế.

```sh
python engine.py download projects/mexico
python engine.py render projects/mexico --audio narration.mp3
```
Có thể tải thủ công từ trang gốc nếu cần, đặt file vào `originals/`, rồi khai `local_path` trong assets.json. Dùng `--font PATH` nếu cần font trên Windows (ví dụ C:/Windows/Fonts/arial.ttf); mặc định Linux dùng DejaVu. Bản dựng bỏ tiếng gốc của footage, nhận một track voice-over đã chuẩn hóa thời lượng. Không có TTS tự động. Không dùng `--test` cho phim thật.

## Demo thật: hồ sơ nguồn có thật, chưa có media
`examples/mexico_project/` chứa 5 scene (15 giây) và 3 nguồn thật từ V1, rà soát lại metadata bằng trình duyệt: 1896 phim Chapultepec, ảnh chợ San Juan (1953 theo tên hồ sơ, trường Date ghi 2016, cần xác minh), ảnh Calle de Guatemala 29/02/1960. Hai ảnh được xem trực tuyến, phim chưa xem được; tất cả giữ REVIEW, không được tự động render. Film có độ phân giải gốc 200×140. Không có file media thật trong ZIP. Tải từ URL gốc sau kiểm tra, không lấy từ YouTube đối thủ.

## Mức độ hoàn thiện
- Code: SRT parser, scene planning, Wikimedia Commons search, LOC discovery, lexical ranking, explicit approval gate, media download, SHA256, FFprobe, render, CSV/credits.
- Offline: 4 unit tests pass; render 15.0 s 1280×720 H264/AAC with synthetic image/video fixtures pass. This is a technical test only.
- Online: API parameters researched against official docs, but live API calls and downloads failed DNS in this environment; not integration-tested. Europeana needs API key and is not implemented. LOC resolves leads only; no automatic LOC media extraction.
- Agent/manual: fact-check, visual/date/rights review, search refinement, video source in/out, historical context. No semantic video recognition, music licensing or automatic subtitle alignment. No cross-project database yet. Rights approval is a human checkpoint, not legal certification.
- 25fps means scene durations quantized to 40 ms. Still zoom is intentionally subtle. Source footage sound muted; video playback native speed. No interpolation/colorization. No guaranteed 4-hook scenes if SRT breaks differ.

See `SKILL.md` for agent instructions, `references/sources.md` for archive catalog, `CHANGELOG.md`, and example project. Technical test MP4 is delivered separately to keep package lightweight.
