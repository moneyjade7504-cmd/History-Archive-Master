# History Archive Master V10 — Historical Intelligence Agent

**Start here:** [INTELLIGENCE_README.md](INTELLIGENCE_README.md). V10 adds archive-first opportunities, scholarly metadata, evidence review and real SRT handoff, while preserving V9/V8 commands.

# HISTORY ARCHIVE MASTER V9 — Market & Source Intelligence

New V9 research commands and GitHub workflows: see [MARKET_README.md](MARKET_README.md). V8 production instructions below are preserved.

# HISTORY ARCHIVE MASTER V8.0 — GitHub-ready integrated edition

**Vietnamese / Tiếng Việt**. Project local Windows/Linux/macOS, kết hợp research → SRT → tư liệu → phân tích clip → duyệt → render. Đây là bản tích hợp có code thực thi, không phải hệ thống hoàn toàn tự động. Không bao gồm phim tư liệu gốc, API live và Ollama live chưa được kiểm thử. GitHub Actions là workflow có sẵn nhưng chưa được chạy trên GitHub. Không có công cụ phục chế AI 4K thực, không tự chứng minh lịch sử, không tự xác nhận bản quyền, không tự tạo Chibi animation; có thể nhập media Chibi/AI/bản đồ đã tạo ở ngoài.

## 1. Cài đặt

Python 3.10+, FFmpeg/ffprobe trên PATH. Windows: cài Python https://www.python.org/downloads/windows/ và FFmpeg https://ffmpeg.org/download.html (hoặc `winget install --id Gyan.FFmpeg -e`), mở lại terminal, chạy `SETUP_WINDOWS.bat`.

```bat
py -3 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
set ARCHIVE_USER_AGENT=MyHistoryResearch/8.0 (contact: YOUR_EMAIL)
python master.py doctor
python master.py --help
```

Linux/macOS: `python3 -m venv .venv`, `source .venv/bin/activate`, cài requirements như trên; `export ARCHIVE_USER_AGENT='... contact ...'`. Europeana tùy chọn: đặt `EUROPEANA_API_KEY` trong terminal; không commit token. `.env.example` chỉ là mẫu, không tự load. `doctor` kiểm tra ba kho công khai; Europeana chỉ kiểm tra key có được đặt. Nếu một kho báo 403/429/DNS, không vượt hạn chế; dùng kho khác hoặc browser/manual import.

## 2. Workflow theo dự án

```bat
python master.py init projects/mexico --srt examples/mexico.srt --topic "Mexico de antano" --place Mexico --year "1896-1960"
python master.py search projects/mexico --limit 3
python master.py report projects/mexico
```

Hoặc chạy `SEARCH_DEMO.bat`. Mở `projects/mexico/review.html`. `scenes.json` lưu thời lượng theo SRT, câu thoại, địa điểm, năm và query (tự tạo từ khóa, chưa dịch tự động). 10s đầu ưu tiên đoạn 2.5s, phần còn lại tối đa 6s; có thể nhiều hơn 4 cảnh hook nếu cue ngắn. `assets.json` chứa metadata và `candidates.json` chứa điểm tương đồng từ khóa/ngày; `search_errors.json` giữ lỗi. Các adapter: Commons video, IA movies, LOC film catalog, Commons images, LOC general documents; Europeana tùy key (`--providers commons,ia,loc,commons_images,loc_documents,europeana`). LOC và tài liệu chỉ là hồ sơ, chưa tải tự động. Search nhiều scene có thể chậm; giảm query và limit nếu cần.

### Quyền và tải

Mở hồ sơ nguồn, xem quyền của chính file, tác giả, niên đại, quốc gia phát hành, quyền thương mại/chỉnh sửa, âm thanh, điều kiện attribution/share-alike. Không tự phê duyệt PDM/CC metadata. Lệnh minh họa bên dưới dùng `ASSET_ID` và URL giả định; thay bằng ID và bằng chứng đã kiểm chứng, không chạy nguyên mẫu:

```bat
python master.py approve projects/mexico ASSET_ID --license "CC BY 4.0" --license-url "https://creativecommons.org/licenses/by/4.0/" --evidence "https://EXACT-RECORD" --creator "AUTHOR" --provenance ARCHIVE_ORIGINAL --note "Reviewed commercial use and all conditions"
python master.py download projects/mexico --ids ASSET_ID
```

`download` hỗ trợ Commons/IA direct media và Europeana direct URL (nếu có), retry, resume có điều kiện, giới hạn 500MiB/file, ffprobe, SHA-256, SHA-1 nếu có catalog. Giữ original. `REVIEW` / `BLOCKED` không được tải tự động. Điều khoản archive vẫn áp dụng. Không lưu dữ liệu nhạy cảm trong manifest. Đối với file tải thủ công hợp pháp, hoặc ảnh/tranh/bản đồ/Chibi/AI tự tạo:

```bat
python master.py import projects/mexico CHIBI01 animation.mp4 --title "Recreacion" --source "local:own-production" --creator "Your studio" --provenance AI_RECONSTRUCTION
```

Sau đó duyệt quyền bằng `approve` (nguồn tự sản xuất có thể ghi bằng chứng nội bộ và quyền sở hữu). Chọn đúng provenance: ARCHIVE_ORIGINAL, PERIOD_ARTIFACT, LATER_ARTWORK, MODERN_SITE, DRAMATIZATION, AI_RECONSTRUCTION, TEST_ONLY. Không gọi ảnh AI là phim gốc.

### Phân tích phim và chọn cảnh

```bat
python master.py analyze projects/mexico --ids ASSET_ID --window 8 --max-clips 100
python master.py suggest projects/mexico
```

`analysis/clips.json` ghi clip bounds và sample time, ảnh JPEG và contact sheets. FFmpeg phát hiện thay đổi hình ảnh bằng scene score, chia các đoạn dài thành cửa sổ. Đây không phải nhận diện nội dung. Thêm `--model YOUR_LOCAL_VISION_MODEL` nếu đã cài Ollama và tải một model hỗ trợ vision, chạy server tại 127.0.0.1:11434. API gửi frame mẫu vào local, nhận mô tả/tag ES; không nhận diện chính xác người/năm/quyền. Live Ollama chưa kiểm thử; nếu lỗi, vẫn lưu clip và báo lỗi. Docs: https://github.com/ollama/ollama/blob/main/docs/api.md . `suggest` dùng metadata và tag, không tự phê duyệt, giới hạn 5 ứng viên. Hãy xem cả đoạn phim, không chỉ thumbnail.

```bat
python master.py select projects/mexico SC0001 ASSET_ID --start 0 --end 2.5 --note "Watched complete interval, verified relevance and date"
python master.py claim projects/mexico SC0001 --status VERIFIED --source "https://EXACT-HISTORICAL-REFERENCE" --note "Verified claim against primary evidence"
```

Lặp cho mọi scene. Claim block là lời thoại của scene, có thể chứa nhiều dữ kiện; người duyệt phải kiểm tất cả. Có thể cung cấp nhiều `--source`. Sửa kịch bản nếu DISPUTED rồi tạo lại dự án hoặc review lại mọi claim liên quan. Khi chỉnh JSON thủ công, kiểm tra lại dữ liệu. Các nhãn quyền chỉ ghi nhận đánh giá của người dùng, không bảo đảm pháp lý.

### Phục chế và thư viện

```bat
python master.py restore projects/mexico ASSET_ID --width 1920
python master.py library index --project projects/mexico
python master.py library search --query Mexico
```

`restore` tạo bản derivative riêng, denoise + Lanczos resize, bỏ audio; không sinh chi tiết, không sửa original, không tự dùng derivative khi render. Nếu muốn dùng derivative, nhập nó như asset mới với nguồn và nhãn giải thích phục chế; duyệt lại. SQLite lưu đường dẫn file local, SHA-256 và metadata (không copy media; khi di chuyển file cần index lại). Tìm theo title/metadata, không phải vector search.

### Render và hồ sơ xuất

```bat
python master.py render projects/mexico --audio narration.mp3 --resolution 1080p
```

FFmpeg H.264, 25fps, 720p/1080p, ảnh zoom nhẹ, giữ tỉ lệ ảnh/phim gốc, nhãn provenance/niên đại và ID/tác giả/giấy phép; lời bình là file audio bạn cung cấp, bỏ audio gốc, nối scene theo timeline. Không tự tạo voiceover hoặc nhạc. Render chính thức qua master.py đòi đủ quyền, hash, visual review, clip bounds và claim review. `--test` chỉ dùng cho kiểm thử; video test có tên TECHNICAL_TEST.mp4, synthetic có nhãn rõ. Các CLI cũ (`engine.py`, `archive_net.py`) vẫn tồn tại để tương thích; dùng master.py cho quy trình mới. Output: documentary.mp4, asset_manifest.csv, scene_media_map.csv, credits_es.md, claims_es.md, rights_review.md, review.html (chạy report để cập nhật). Kiểm tra thủ công toàn bộ phim trước khi đăng.

## 3. Đưa lên GitHub

Giải nén, mở terminal trong thư mục chứa README.md (không phải thư mục cha), tạo repo **History-Archive-Master** trên GitHub, ưu tiên private nếu có tài liệu được cấp quyền riêng. Không chọn tạo README sẵn nếu muốn push dễ dàng. Dùng GitHub Desktop hoặc:

```bash
git init -b main
git add .
git commit -m "History Archive Master V8.0"
git remote add origin https://github.com/YOUR_USERNAME/History-Archive-Master.git
git push -u origin main
```

Thay YOUR_USERNAME bằng tài khoản thật. Không push API key, media gốc, project output hoặc dữ liệu bên thứ ba không có quyền phân phối. File `.gitignore` loại mặc định các folder local/media. Kiểm tra `git status` trước push.

**Chạy thử API trên GitHub**: Settings → Secrets and variables → Actions → Variables → New repository variable `ARCHIVE_USER_AGENT` (giá trị contact thật, không phải secret). Actions → Search public historical archives → Run workflow → nhập topic/place/years → xem log → tải artifact `archive-catalog-review`. Nếu một số provider từ chối IP runner thì xem search_errors.json; không đảm bảo GitHub được mọi kho chấp nhận. Workflow chỉ tìm metadata, không phê duyệt quyền.

**Tải phim từ GitHub**: chỉ khi quyền phân phối qua artifact GitHub đã được xác minh (nên repo private). Tạo `reviewed/mexico/` chứa assets.json, scenes.json (claims.json/input.srt tùy chọn) từ project đã duyệt bằng `approve`, không chứa media/key. Commit folder JSON; Actions → Download reviewed archival media → Run workflow → nhập `reviewed/mexico` và danh sách ID đã duyệt. Workflow tải file và tạo preview, upload artifact `reviewed-archive-media` lưu 7 ngày. GitHub có hạn mức storage/runtime. Tải artifact, giải nén và tiếp tục review/render local. Không mặc định quyền tải về đồng nghĩa quyền chia sẻ công khai. Các workflow cần được chạy thử thật sau khi push; CI Linux/Windows chưa chạy trên GitHub.

## 4. Kiểm thử local

```bash
python -m unittest discover -s tests -p 'test*.py' -v
python tests/smoke.py
python tests/integration_demo.py artifacts/technical_demo
```

Demo sinh test pattern/ảnh/tone, không phải tư liệu. Xem TEST_REPORT.txt. Bản này không chứa video lịch sử thật. Catalog có thật mẫu `examples/mexico_project/` giữ trạng thái REVIEW. Để migrate project V3, giữ JSON và tạo claims.json theo cấu trúc mẫu; kiểm tra SHA-256. Có thể tạo project V8 mới dễ hơn. Không chạy nhiều tiến trình ghi cùng project một lúc.

## 5. Tài liệu

`SKILL.md` là hướng dẫn Agent; `references/` giữ V1–V3 và API docs. `CHANGELOG.md` ghi thay đổi. Mã này được cung cấp để bạn kiểm tra, sửa và chọn license khi xuất bản; không bao gồm giấy phép cho tài sản của bên thứ ba.
