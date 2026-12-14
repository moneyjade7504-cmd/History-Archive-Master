# V9 Market & Source Intelligence

## Chạy Windows / GitHub
Kế thừa V8. Cài Python, FFmpeg và `python -m pip install -r requirements.txt` hoặc SETUP_WINDOWS.bat. Tạo API key trong Google Cloud, bật YouTube Data API v3, giới hạn key cho API này: https://developers.google.com/youtube/data/getting-started. Không gửi key qua chat hoặc commit key.

GitHub Settings → Secrets and variables → Actions: secret `YOUTUBE_API_KEY`; variable `ARCHIVE_USER_AGENT` chứa tên ứng dụng và contact hợp lệ cho API lưu trữ. Hai workflow mới chạy thủ công: Historical market research; Research archive sources for a topic. Workflow tải media V8 không thay đổi: chỉ dùng manifest đã duyệt. Không cần YouTube key để tìm tư liệu archive.

Windows PowerShell:
```powershell
$env:YOUTUBE_API_KEY='YOUR_KEY'
$env:ARCHIVE_USER_AGENT='HistoryArchiveMaster/9.0 (contact: YOUR_EMAIL)'
python market_research.py profiles
python market_research.py scan --profiles es_history,mx_nostalgia,es_nostalgia,us_latino --days 90 --limit 15 --out artifacts/market
python market_research.py pack --profile mx_nostalgia --topic mexico1896 --out projects/mexico1896
```
Offline demo (curated catalog data only, no API calls):
```powershell
python market_research.py pack --profile mx_nostalgia --topic mexico1896 --out projects/offline_demo --offline
```
Edit `market/profiles.json` to add topics and local/English queries. `scan` samples one search per topic and then fetches public video details; quota limits depend on the Google project. `--order date` or `viewCount` changes sampling, not guaranteed completeness. Duration is exported as ISO 8601; the search does not exclude Shorts, so review duration and format manually. Regions are availability filters, not viewer location; language is relevance, not exact language detection. Counts are global public totals; no CTR, RPM, VPH, actual search volume or outlier claims. No automatic topic ranking from API metrics. Inspect videos yourself and choose a topic. API data is separate from archive media and must never be downloaded as competitor footage. Refresh or delete stored API data within applicable policy limits (normally 30 days); GitHub artifacts expire after 7 days. Do not commit API output; comply with branding and policies before distributing a public API client.

`pack` creates a topic research project compatible with master.py, with archive candidates, metadata, rights notes, query list, review.html and CSVs. The generated 5-second SRT is a research placeholder, not narration. Use a real script/SRT before production. Curated leads are never approved. Candidate count is not the number of usable films. See `README.md` for `master.py approve`, `download`, `analyze`, `select`, `claim`, `render`. Do not approve a film unless commercial reuse, derivatives, territories and modern restoration/audio rights have been reviewed. Archive downloads only, no YouTube extraction. No scraping paywalled collections.

Sources and policies: https://developers.google.com/youtube/data/reference/rest/v3/search/list ; https://developers.google.com/youtube/data/reference/rest/v3/videos/list ; https://developers.google.com/youtube/terms/developer-policies .

## Limitations
8 profile configurations (6 countries, 5 languages), not full live market coverage. Current online scan, archive download, Windows and Actions not run in this environment. Curated sample is from web catalog research, not API responses. Some collections are manual leads only. No API key included. V8 modules retained; no new independent fact verification or AI video recognition testing in V9.
