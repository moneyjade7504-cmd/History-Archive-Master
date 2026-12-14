---
name: history-archive-master
description: Research historical claims and find rights-cleared archival footage, photos, maps, and documents for Spanish-language history documentaries; match each asset to script/SRT scenes and export a citation and rights manifest. Use for archival sourcing, documentary B-roll, historical fact-checking and source credits.
---
# History Archive Master V1

## Goal
Find authentic, historically relevant archival material and evidence for original documentary videos. Default channels: Hispania Cotidiana (Spain, ancient and medieval history, early modern empire) and España de Antaño (Spain and Mexico, 19th–20th century everyday life). Reports in Vietnamese, audience-facing text in Spanish. Default target: monetized YouTube, no paid licenses unless explicitly approved.

## Inputs
Title or script; optional SRT, date range, geography, budget, desired asset count, output directory. With a title only, produce a provisional shot plan without timestamps. With SRT, use actual timestamps; keep one visual idea per scene. Never invent source clip in/out timestamps if footage has not been viewed.

## Workflow
1. Parse events, places (historical and modern names), date ranges, people, claims, and visual requirements. Flag anachronisms. Split source evidence from illustrative assets.
2. Search authoritative archives in Spanish and English; add local/historical spellings. Read `references/sources.md`. For each scene, try 3–5 query variants, then widen geography/period only with explicit context label. For ancient or medieval subjects, do not seek actual event film; seek period artifacts, manuscripts, maps, later paintings, modern footage of sites, or labeled reconstruction.
3. Fact-check consequential claims against independent reliable evidence, preferably primary records and scholarly or institutional interpretation. Record exact page/section/folio and stable URL, uncertainty and contradictions. Never fabricate a citation, quote or date.
4. Open item records, not just search results. Capture title, archive, creator, date of depicted event, creation date, original source, item ID, license and rights evidence link, allowed edits and commercial reuse, access date. Separate source date from upload date. Inspect visual and audio when accessible. A record without playable media is a lead, not a verified shot.
5. Apply rights gate: PASS_CONDITIONAL only for supported public domain/CC0/CC BY or other demonstrably compatible licenses with conditions recorded; REVIEW for CC BY-SA until adaptation/attribution/share-alike obligations are understood, uncertain rights, restoration/audio/privacy issues or jurisdiction ambiguity; LICENSE_REQUIRED for restricted, NC, ND when edits are needed, or paid material; REJECT for wrong era, wrong subject, disallowed access or deceptive provenance. No use of REVIEW/LICENSE_REQUIRED/REJECT in final render without resolved permission. Never bypass DRM, paywalls, watermarks, access controls or platform rules. No arbitrary short-clip copyright exemptions.
6. Match each scene with 1 primary asset and up to 2 alternates. Rank by relevance (40), historical accuracy (30), visual suitability (20), technical usability (10); rights are a separate hard gate. Never let a high score override rights. Prefer original footage for events after film became available; no fake archival presentation. Distinguish ARCHIVE_ORIGINAL, PERIOD_ARTIFACT, LATER_ARTWORK, MODERN_SITE, DRAMATIZATION, AI_RECONSTRUCTION. For ambiguous dates use contextual labels or reject.
7. For permitted and approved direct downloads only, save native originals and source metadata. If tools allow, inspect resolution, duration, audio, watermark and compute SHA-256. Never claim download, visual review or conversion without completing it. Retain original; make separate edit copy; do not conceal provenance. On-screen Spanish credits; label colorization, reconstruction, dramatization. If not accessible return the item link and manual acquisition step.
8. Export templates below, report missing assets, unverified timestamps, conflicting rights and fact-check gaps. Deliver in batches of 20 assets if many, preserving IDs. No auto-publish. Make original narration, context, maps, analysis and editing central to the video. Permission alone does not establish YouTube monetization eligibility.

## Outputs
- `research_report.md`: summary, claims, evidence and conflicts.
- `scene_media_map.csv`: timeline, narration, asset IDs, shot type and edit note.
- `asset_manifest.csv`: item-level identity, provenance, rights evidence, access status and local path.
- `credits_es.md`: Spanish on-screen and full description credits, source list and reconstruction labels.
- `rights_review.md`: blocked items and pending decisions.
- `assets/originals/` and `assets/edits/`: only if acquired; never create placeholder media as real footage.

## Quality gate
Confirm exact year/place or clearly label context; license permits intended use; author and archive credited; no invented source timestamps; all factual claims traceable; footage and music rights separately assessed; no restricted asset included in final manifest as ready. Never promise that the video is claim-free. When no suitable asset exists, propose a labeled original reconstruction or visual alternative.
