# V10 intelligence extension

For market-to-documentary research, read INTELLIGENCE_README.md. Run `intelligence.py opportunities` before dossier. Keep YouTube statistics in a separate research-only report; no derived metrics without applicable permission. Archive readiness is metadata only. Use `dossier` to prepare evidence candidates and a Spanish outline, never mark claims verified from catalog metadata. `handoff` requires real SRT and resets approval. Use original archival media only after provenance, visual and rights review. Never substitute modern footage or AI reconstruction without explicit label.

---
name: history-archive-master
description: Research historical sources, acquire approved archive footage, analyze clips, match SRT, build cited documentary edits. Review required before reuse.
version: 8.0.0
---
# HISTORY ARCHIVE MASTER V8

## Inputs
Title, script ES, SRT, optional place/year, target channel, narration audio. Never invent timestamps or historical proof. If SRT unavailable, prepare research leads only.

## Workflow
1. Identify claims, place, date, people, source type; prefer primary evidence and independent scholarship. Use archival catalogs and Spanish/English queries. Original film only where filming existed; older periods use artifact, contemporary document, later art or explicitly labelled reconstruction.
2. Run `master.py init`, edit queries, then `search` and `report`. Separate rights, relevance, authenticity and source date. Search metadata alone is not verification. Keep all errors; do not imply failed providers succeeded.
3. Review each exact media record. Reject unknown/NC/ND/restricted material for automated commercial use. Evaluate CC BY-SA and any jurisdiction or third-party conditions individually. Use `approve` only after human evidence review. Keep URL, creator, institution, date, license, evidence, review note. Do not fabricate metadata or grant permissions.
4. `download` or lawful `import`; verify hash and ffprobe. Preserve originals. Never bypass access controls. No media available: use research lead/placeholder, not fake archive. If using GitHub Actions, check rights to share artifacts too.
5. `analyze` produces contact sheets and clip bounds; optional local Ollama gives descriptions, never proof. `suggest` proposes clips. Review full interval, compare dates/places, avoid duplicate shots. `select` only after full visual review. Label original vs later representation vs modern site vs dramatization vs AI.
6. Review each narration block with verifiable historical sources using `claim`. Unverified/disputed blocks prevent final rendering. Keep `claims_es.md` and `credits_es.md`. Include actual attribution per license.
7. Optional `restore` creates derivative only; mark edited material and preserve original. Use `library index` to deduplicate and reuse candidates, recheck rights when reusing. Import external Chibi, maps and AI assets as separate labeled media, not original evidence.
8. `render` using narration audio, export MP4 and manifests; check full runtime, credits, audio, aspect ratio and every scene. Synthetic test is not historical footage. Do not claim a real download or live integration unless a tool or log verifies it.

## Channel defaults
Hispania Cotidiana: artifact, manuscript, historic maps, museum image and reconstruction; no fake ancient footage. España de Antaño: prefer genuine period films and photos. Spanish on-screen labels and credits. Hook approx. 4 visual beats in first 10 seconds where SRT permits, then 3–6s scenes, adapting to intelligibility.

## Outputs
assets.json / asset_manifest.csv, scenes.json / scene_media_map.csv, candidates.json, search_errors.json, analysis/clips.json and contact sheets, clip_suggestions.json, claims.json / claims_es.md, credits_es.md, rights_review.md, review.html, documentary.mp4 (only after gates). See README.md for commands.

## V9 market research
Use market_research.py profiles, scan and pack (see MARKET_README.md). Start with regional/local-language hypotheses, not invented market metrics. Keep competitor videos RESEARCH_ONLY. Find archives independently with local and English queries. Review source date, provenance, commercial rights and each clip. Curated and API candidates are unapproved. Never represent a later reenactment as footage. Export topic brief, source links and rights review before downloading.
