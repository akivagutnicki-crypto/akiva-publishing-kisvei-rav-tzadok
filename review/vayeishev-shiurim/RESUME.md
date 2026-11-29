# Vayeishev and Chanukah shiur publication — complete

Status: published and verified on November 29, 2026. Do not repeat the uploads or rerun the additive publisher: all nine new IDs are already in the live catalog.

## Live publication

- Reader Audio: https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/library/#/audio
- Unified Word: https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/library/audio/transcripts/vayeishev-chanukah/Compendium.docx
- Unified PDF: https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/library/audio/transcripts/vayeishev-chanukah/Compendium.pdf
- Merged PR: https://github.com/akivagutnicki-crypto/akiva-publishing-kisvei-rav-tzadok/pull/156
- Published commit: 3e2640f0eee8a6425e2527a87f2d126320ee6bdf
- Successful preview: https://github.com/akivagutnicki-crypto/akiva-publishing-kisvei-rav-tzadok/actions/runs/46277241731
- Successful publication and live verification: https://github.com/akivagutnicki-crypto/akiva-publishing-kisvei-rav-tzadok/actions/runs/46277704484

## Completed verification

- Nine unique original recordings assembled from the 69 already stored parts. Full-file SHA-256 hashes match the original recordings. Eleven supplied copies include two byte-identical duplicate pairs; only nine unique new cards were published.
- Nine individual DOCX/PDF transcript pairs and the unified DOCX/PDF compendium published. Original body wording preserved, with semantic titles, headings and subheadings.
- 85 native Word footnotes across the individual files, repeated as 85 in the unified volume; reference corrections and qualified attributions remain in notes.
- All individual PDF pages and all 67 compendium pages reviewed. The continuation inspection completed contact sheets 12 and 13, covering pages 45–52.
- Desktop (1280px) and mobile (375px) playback checks passed for all eleven total cards, in preview and live: duration, playback, seeking, speed, saved listening position, resume after navigation, matching Word/PDF links, source links and home navigation.
- Fixed a real saved-position bug: unloading an audio element after leaving the page could overwrite the saved position with zero. Released elements can no longer overwrite saved state.
- Live hashes verified for all authorized assets. All nine new recordings returned valid 206 byte-range responses for seeking.
- All 44,202 existing files accounted for. 44,198 remained byte-identical; the 33 added/changed paths were restricted to the authorized Audio publication and its Reader/cache integration. Both previous Audio entries and existing collections were retained.
- Removed the obsolete proof-build workflow. Full-rebuild skip markers and mirror triggers include this publisher; mirror discovery also detects it automatically.

## Finished files saved

Verified saving receipts confirm ten final Word files, ten final PDFs, and the updated ten-document Word ZIP. The supplied unified Word and ZIP were replaced as new versions, retaining their histories. The original MP3 Library items were reused without re-uploading.

The existing personal Mafteach JSON and source/footnote review were updated after successful publication. Mafteach now links every recording to the saved Word/PDF files, records revised compendium page ranges, indexes headings and all 85 individual footnotes, and marks publication complete. The detailed publication verification JSON is saved alongside them.

## Qualifications

These are Letter reader transcripts, not newly typeset 7×10 KDP interiors. No full 6:08:56 audio-word audit is claimed. Matching printed-edition page numbers and some secondary oral attributions retain the qualifications recorded in the source review and footnotes.

## Repository source records

The authoritative manifest, audio assembly order and hashes remain in incoming/vayeishev-chanukah-20261129/. The reviewed final documents remain in dist/library/audio/transcripts/vayeishev-chanukah/. PDF proof qualifications remain in review/vayeishev-shiurim/render-summary.json.

The successful publication run retains the exact playback, hash, range and preservation reports in its vayeishev-audio-evidence artifact. No further publication work is pending.
