# V10 — Historical Intelligence Agent

Mục tiêu: nghiên cứu thị trường → lựa chọn chủ đề dựa trên khả năng sản xuất có tư liệu → hồ sơ bằng chứng → đề cương tiếng Tây Ban Nha → dự án SRT → quy trình duyệt quyền, tải và dựng V9/V8.

## 1. Setup (Windows hoặc Linux)
Cài Python 3.10+, FFmpeg (cho bước dựng), `python -m pip install -r requirements.txt`. Có thể dùng `SETUP_WINDOWS.bat` kế thừa. Đặt biến môi trường `ARCHIVE_USER_AGENT` chứa tên ứng dụng và email liên hệ; `YOUTUBE_API_KEY` chỉ khi thu thập số liệu công khai YouTube; `EUROPEANA_API_KEY` nếu chọn Europeana; `CROSSREF_MAILTO` tùy chọn. Không commit khóa hoặc dữ liệu API lên GitHub. Không cần tài khoản trả phí cho Crossref public API. Xem các điều khoản của từng kho.

## 2. Chọn chủ đề
```bash
python intelligence.py opportunities --profiles es_history,mx_nostalgia,es_nostalgia,us_latino --out projects/opportunities_sample
python intelligence.py opportunities --profiles mx_nostalgia --archives --market --limit 5 --out projects/opportunities_live
```
Mở `opportunities.html`. `--archives` gọi các kho đã chọn (mặc định Commons video, Commons ảnh, LOC) bằng một truy vấn archive mỗi chủ đề, giới hạn 5 kết quả mỗi kho; không phải khảo sát toàn bộ kho. `--market` gọi YouTube riêng, cần key và quota (search.list tốn quota); số liệu gốc nằm trong `market_raw`. Nếu lỗi một phần, CLI trả mã 2 và giữ kết quả, xem errors.json. `--profiles` nhận ID trong market/profiles.json. Thêm chủ đề tùy ý bằng cách bổ sung ID, title, place, years, ít nhất 3 queries vào cấu hình; query 1 dùng market; query 2 dùng archive scan; dossier dùng các queries. Không dùng dữ liệu mẫu để kết luận thị trường đang trend.

Điểm archive readiness /100 = tối đa 30 từ số hồ sơ khớp niên đại (10/hồ sơ), tối đa 30 từ media có URL trực tiếp (15/hồ sơ), tối đa 20 từ giấy phép ứng viên (10/hồ sơ), tối đa 20 từ số kho khác nhau (10/kho). Loại hồ sơ bị chặn và ngoài niên đại khỏi điểm; ngày không rõ không được cộng điểm. Trùng URL chỉ tính một lần. Đây là điểm metadata tùy chọn của sản phẩm, không phải điểm chất lượng video, CTR, viral, audience demand hoặc quyền thương mại. Các kho có thể chứa cùng một bản phim; trùng nội dung cần kiểm tra hash và provenance. Không tính điểm từ số liệu API YouTube: chính sách dẫn xuất dữ liệu yêu cầu quyền riêng cho các trường hợp được chấp thuận. Dữ liệu YouTube ở báo cáo riêng, phải làm mới/xóa trong thời hạn áp dụng (thông thường tối đa 30 ngày), không lưu lịch sử vĩnh viễn. Chính sách: https://developers.google.com/youtube/terms/developer-policies và https://developers.google.com/youtube/terms/derived-metrics-policy.

## 3. Hồ sơ nghiên cứu sâu
```bash
python intelligence.py dossier --profile mx_nostalgia --topic mexico1896 --offline --out projects/mexico_sample
python intelligence.py dossier --profile mx_nostalgia --topic mexico1896 --out projects/mexico_live
```
Online tìm hồ sơ archive V9 và metadata Crossref (không tải bài toàn văn, không suy diễn claim từ title). `--no-bibliography` bỏ Crossref. API docs: https://www.crossref.org/documentation/retrieve-metadata/rest-api/. Không tự nhận định lịch sử từ metadata. `market/evidence.json` chứa 4 mệnh đề ứng viên có URL và vị trí đối chiếu; mới kiểm tra trích đoạn/hồ sơ, không phải xác minh toàn văn. `market/editorial.json` có đề cương tùy chủ đề, còn lại dùng khung câu hỏi 5 phần, không tự bịa chi tiết. Đề cương không phải script hoàn chỉnh.

Outputs: research_brief.json (phạm vi, lỗi và điểm), source_review.html (link hồ sơ và link media nếu có), evidence_review.html, evidence.json, claim_candidates.json, outline_es.md, media_plan.csv (beat, câu hỏi, tài liệu ứng viên, chưa gán timestamp), archive_project/ (tương thích V9). SRT trong archive_project chỉ là placeholder tìm kiếm, không dựng video từ nó. Xác minh nội dung, niên đại, địa điểm, từng trang và quyền sử dụng trước khi phê duyệt. Các bản phục chế hiện đại phải kiểm tra riêng.

## 4. Chuyển sang sản xuất
Viết lời bình bằng tiếng Tây Ban Nha sau khi duyệt evidence, tạo SRT thật. Sau đó:
```bash
python intelligence.py handoff --dossier projects/mexico_sample --srt my_real.srt --out projects/mexico_production
python master.py --help
```
Handoff giữ ID hồ sơ nhưng reset duyệt, gắn danh sách ứng viên theo câu thoại; không chuyển file local. Dùng lệnh master.py kế thừa để search, approve, download, analyze, select, claim, render. Các claim phải được duyệt thủ công với nguồn và ghi chú, media phải có quyền và xác minh hình ảnh. Xem README.md V9/V8 để biết chính xác tham số. Không tải phim đối thủ; video đối thủ chỉ dùng làm tham khảo. Không dùng dữ liệu thị trường để chứng minh sự kiện lịch sử.

## 5. GitHub
Hai workflow mới: Historical topic opportunities và Historical intelligence dossier. Chạy thử offline trước; sau đó bật live_archives, khai báo repository variable ARCHIVE_USER_AGENT và secrets YOUTUBE_API_KEY, CROSSREF_MAILTO (tùy chọn). Workflow archive-download kế thừa V9 chỉ tải tài liệu đã duyệt. Artifacts 7 ngày; xóa hoặc làm mới báo cáo YouTube đúng hạn. Không có secret trong ZIP. Chưa chạy GitHub Actions thực tế hoặc tải phim thật trong môi trường ChatGPT; mẫu offline có dữ liệu hồ sơ đã kiểm tra trên web, không chứa bytes video.
