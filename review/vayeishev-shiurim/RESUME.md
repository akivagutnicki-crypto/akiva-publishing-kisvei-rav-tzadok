# Resume Vayeishev and Chanukah shiur publication

Status: preparation and all audio transfers are complete; public Reader publication and live playback verification are pending. This is a checkpoint, not a completed publication.

## Completed
- Nine unique original MP3 recordings (eleven supplied copies; two byte-identical duplicates).
- Ten revised DOCX files: nine individual transcripts plus a unified compendium.
- 85 native Word footnotes across the nine shiurim, repeated as 85 in the unified edition. Semantic titles, headings and subheadings.
- Original transcript body text preserved. Reference corrections and qualified attributions appear in footnotes.
- Ten PDFs generated through actual Sefer Pro. Individual page counts: 6, 6, 8, 8, 8, 10, 8, 9, 7. Compendium: 67 pages.
- Source passages checked through Akiva reader/MCP and primary texts. No complete six-hour audio-word audit is claimed.
- All audio bytes transferred and checked against original byte hashes. The first three recordings are whole-file parts; the remaining six are split into 66 verified Git blobs. Do not upload them again.

## Repository inputs
- incoming/vayeishev-chanukah-20261129/manifest.json: nine recording/transcript pairs and full-file hashes.
- incoming/vayeishev-chanukah-20261129/audio-parts.json: authoritative assembly order and chunk byte hashes. It replaces an earlier 20 MiB chunk plan.
- incoming/vayeishev-chanukah-20261129/parts/: all 69 part files.
- dist/library/audio/transcripts/vayeishev-chanukah/: ten final DOCX and ten final PDF outputs.
- review/vayeishev-shiurim/render-summary.json: PDF audit. allFootnotesPresent and allBodyContentReviewed are true for all ten files. Bidi extraction exceptions were inspected against the exact rendered PDFs; automatic boundary flags are retained honestly.
- scripts/vayeishev-audio-release.py; .github/workflows/vayeishev-audio-release.yml; dist/library/audio-library.js; scripts/test-audio-library.cjs: prepared publisher, UI and desktop/mobile playback tests.

## Finish next
1. Review final changes against current main. Preserve all existing reader books and both existing Audio entries.
2. Before release, inspect .github/workflows/pages.yml and site-mirror.yml. Ensure the new [vayeishev-audio-release] marker skips any competing full rebuild, and add the new publisher workflow name to mirror triggers where needed.
3. Remove the temporary .github/workflows/vayeishev-shiurim-build.yml from the release branch; it refers to an old artifact and was for proof inspection.
4. Final PDF proof contacts: 37 were emitted. All individual PDF pages and unified pages 1–44 and 53–67 were visually inspected. Re-open compendium-contact-12.jpg and compendium-contact-13.jpg (pages 45–52), because one tool output was truncated before they could be seen. Full compressed proof images are on shiurim-proof-20261129 at commit 0b7514325088938d3bbf03e9e4e79f18cbe8036c. Proof workflow run 46274523447 succeeded.
5. Trigger the branch preview with a [vayeishev-audio-preview] commit. Diagnose any failures. Run the prepared desktop/mobile tests for all eleven total cards, matching Word/PDF links, original audio duration, seeking and resume.
6. After preview passes, merge to main with [vayeishev-audio-release], observe successful publication, and verify live media, byte hashes and preserved baseline.
7. Save the revised unified DOCX and ZIP as new versions of the original supplied files; save the nine individual DOCX files and ten PDFs. Update the existing personal Mafteach JSON and source review after actual publication. Use the current Library batch upload helper. Do not replace source files with stale originals or claim saving succeeded without receipts.
8. Return working unified Word/PDF links and the Reader Audio link. Do not claim KDP certification: these are Letter reader transcripts, not a newly typeset 7×10 KDP interior.

## Local continuation
The existing Mac work directory is work/shiur-publish-20261129, within this task workspace. It holds revised/, pdf/, the updated DOCX bundle, footnote-and-heading-audit.json, current Mafteach/source review drafts, publication-manifest.local.json, and the current Library upload helpers. Original MP3s were retrieved from Downloads; do not ask the user to reattach or repeat setup.

The user has authorized uploading and publication. Keep transcript wording unchanged, explain genuine remaining limitations, and finish autonomously without asking for the same permission again.

