# Global archive expansion — V10.2

9 market profiles, 19 topics and 21 curated catalog records. Country-specific catalog directory: market/archive_directory.json. These are research leads, not acquired films or approvals. Regional profiles are not audience location measurements.

## GitHub Actions
Open Historical intelligence dossier or Research archive sources for a topic. Use profile/topic pairs:
- es_nostalgia / madrid60
- es_nostalgia / madrid1896
- de_history / berlin1920
- de_history / berlin1900
- us_history / sf1906
- us_history / ny1902
- fr_history / paris1900
- en_history / london1900

For live search use Search public historical archives with a specific local-language topic and place; the V10.1 default adapters are commons,ia,commons_images. LOC remains optional because previous requests failed. National archive sites marked MANUAL require separate review or licensing and do not have a new automatic adapter. Curated records can be reviewed without any API using:

    python intelligence.py dossier --profile us_history --topic sf1906 --out artifacts/sf1906 --offline

Use a fresh output path. The offline option returns curated metadata, not a live search. No media is auto-approved. Verify exact filming date, scene content, location, rights, soundtrack and modern restoration before downloading. For early historical periods use original documents, maps and artifacts rather than invented footage.
