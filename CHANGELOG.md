# V10.2 — Global archive expansion
- Adds US history market profile, Spain/Germany/UK topics and 12 reviewed catalog leads across Spain, Germany, USA, France and UK. Review is catalog-level only; no media approval or download.
- Adds country archive directory and offline research pack checks. No new national archive API adapter claimed.

# V10.1 — Live archive search diagnostics
- First live search returned zero candidates; LOC returned HTTP 503/525. Broadens successful empty queries using place and individual years, keeps all catalog candidates unapproved, and logs per-provider outcomes.
- Empty searches return a distinct nonzero code; provider failures remain visible. Default search workflow uses Commons and Internet Archive; LOC adapters remain available as optional inputs.
- Added mocked search and fallback tests. Live API success still requires a fresh manual run.

# V10.0 — GitHub Windows compatibility fix
- Close SQLite connections explicitly after indexing and during tests to release Windows file handles.
- Compare canonical resolved paths in the path integrity test (including Windows 8.3 path aliases).
- Original V10 source imported and verified against release package before these changes. GitHub CI is the verification source for this patch.

# V10.0
- Archive readiness inventory, date-range checks, deduplicated catalog sample and optional live archive scan.
- Crossref bibliographic discovery, evidence candidates with locators, Spanish editorial outline and beat-level media plan.
- Real SRT handoff with review reset, HTML review and two GitHub workflows.
- Two extra archive catalog records (Chapultepec and Puerta del Sol; modern-copy hold).
- No live downloads or GitHub workflow execution in this environment.

# V9.0.0
- Market discovery via official YouTube Data API (key required).
- 8 profiles and 12 topic presets, curated web leads, offline topic packs, CSV/HTML reports.
- Two manual GitHub workflows; no automatic download of competitor media.
- Five new offline tests; live API unverified.

# V8.0.0 — Integrated GitHub-ready edition
- Preserved V3 network adapters, approval and downloader, V2 renderer and V1 references.
- Added Commons bitmap and LOC general catalog search; scene-specific year queries.
- Added master CLI for explicit approval, local media import, frame sampling/scene cuts, contact sheets, optional local Ollama vision, clip suggestions, explicit visual review and claim review.
- Added conservative derivative restoration, SQLite hash index, HTML review and Spanish claim sources, 1080p rendering option.
- Added Windows setup/search BAT and GitHub CI, manual catalog search and reviewed downloads workflows.
- Tested offline and actual FFmpeg synthetic integration; no real archive files downloaded. Live archive/Ollama/GitHub workflows and Windows execution not verified. No automated historical proof, actual AI restoration, Chibi generation or voice generation.
