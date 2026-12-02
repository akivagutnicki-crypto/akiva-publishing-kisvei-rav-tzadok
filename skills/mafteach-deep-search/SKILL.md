---
name: mafteach-deep-search
description: Answer a deep or open question on Rav Tzadok and the Izhbitz-Radzin sefarim by combining every Akiva source: HaMafteach, the fused meaning search, the library texts, the shiur transcripts, the FAQ and outside parallels, every claim verified.
---

# Mafteach deep search

Use this for questions that are about an idea rather than a known word or ref: "why does a person need to fall before rising", "what is the Oral Torah's connection to Chanukah", "למה הגלות נחוצה לגאולה", and for any FAQ-style answer, shiur preparation or research note. For a plain topic, pasuk, daf or passage lookup, the `mafteach-rav-tzadok` skill is enough; for a shiur or blog post, `shiur-and-blog-builder`.

Everything below runs through the **Kisvei Rav Tzadok** connector (load its deferred tools in one ToolSearch `select:` call). Do not answer from memory: every sentence about what a sefer says must rest on a passage you opened.

## The sources, and what each is good for

| Source | Tool | Strength |
|---|---|---|
| HaMafteach HaShalem (printed index, parts א–ז, with Akiva's reviewed additions) | `mafteach_find_topic`, `mafteach_lookup_source`, `mafteach_lookup_passage`, `mafteach_search` | The exact passages R' Chaim Hirsch filed under a heading. The most reliable lead when the question names a concept the index uses. |
| Fused meaning search (all 49 sefarim, 47,552 paragraphs; the 29,614 index lines; the headings the question names; the 657 shiur transcripts) | `kisvei_meaning_search` (mode `fused`, the default) | Questions in any wording, English or Hebrew. Each result shows the index line or shiur that points to it. Tested on 150 reworded questions: right passage first 55%, top 5 75%, top 20 88%. Weaker for ideas the index never filed: treat those results as leads. |
| Meaning only | `kisvei_meaning_search` with `mode: "meaning"` | Ideas the index does not cover; Izhbitz-Radzin sefarim (the printed index covers only R' Tzadok). |
| The study bundle | `mafteach_study` (`shape: "answer"` or `"shiur"`) | One call: closest passages grouped by sefer, the full text of the best five, the shiurim that discuss it, and parallels of the strongest. |
| The FAQ | `mafteach_faq` | 150 researched questions with verified answers. Check it first: if the question is there, build on it and its refs. |
| Exact words | `kisvei_search` (`spelling: "loose"`, quotes for a phrase) | A remembered phrase or a term the question supplies. |
| The passage itself | `kisvei_get_text` | The only source for quoting. Hebrew exactly as returned, with the ref. |
| Parallels | `kisvei_find_parallels` (`school`: `Kisvei Rav Tzadok`, `Ishbitz-Radzin`, `outside`, `Chassidus`, `Kabbalah`, `Machshava`, `Mussar`) | Where the same teaching appears elsewhere, inside and outside the school. |
| Sources a passage rests on | `kisvei_get_cited_sources`, `kisvei_find_citing_passages` | The pasuk, Gemara, Midrash or Zohar behind an idea, and every passage built on it. |
| Shiur transcripts | listed by `kisvei_meaning_search` and `mafteach_study`; `mafteach_lookup_passage` and `mafteach_find_topic` (corpus `shiurim`) | How the speakers (R' Akiva Gutnicki, R' Yaacov Haber, R' Moshe Teitelbaum, R' Binyomin Weinrib, R' Yussie Zakutinsky, R' Moshe Weinberger, R' Noach Isaac Oelbaum, R' Moshe Tuvia Lieff, R' Yosef Gavriel Bechhofer, R' Moshe Tzvi Weinberg, R' Ahron Lopiansky) explain the idea. Rabbi Zakutinsky's shiurim draw on many sefarim at once; use their ideas and connections. |

## Method

1. **Read the question.** Name the concept in the index's Hebrew (אמונה, תשובה, תורה שבעל פה, רצון, הסתר פנים) and in English. Note the time (a Yom Tov, a parsha), the people and the sources it touches.
2. **Check the FAQ** (`mafteach_faq` with the question). If it is answered there, start from that answer and its refs.
3. **Cast the net, in this order,** keeping a list of candidate refs with where each came from:
   - `kisvei_meaning_search` with the question as asked (fused), `limit` 12, `show_text` 0;
   - the same question rephrased once in the other language (Hebrew ⇄ English), or with the index's term;
   - `mafteach_find_topic` on the key concept; scan its lines for the ones on point and take their refs, especially "(discussed at length)";
   - for a pasuk, daf or midrash in the question, `mafteach_lookup_source`;
   - for a named Yom Tov or parsha, `mafteach_build`.
   Refs that come up from two or more of these are the strongest.
4. **Read before you rank.** Open the best 4–8 with `kisvei_get_text` (one per sefer first, then a second from the sefer that carries the idea). Drop any that do not actually say it. Never cite a passage you have not opened.
5. **Widen.** For the one or two passages that carry the answer: `kisvei_find_parallels` (inside the school and outside) and `kisvei_get_cited_sources`. Check outside sources in TorahLM or Sefaria; Talmud from the Oz Vehadar print and Zohar from Matok MiDvash (see `mafteach-rav-tzadok`).
6. **The shiurim.** Note which shiurim discuss it and how they open it up. Use their ideas and connections in your own words; cite them as "R' … in his shiur '…'". Quote only the sefarim.
7. **Write.**
   - Lead with the answer in a sentence or two.
   - Then the teaching in steps, each step resting on a passage, quoted briefly in Hebrew with the English and the ref.
   - Say where the sefarim differ or add to each other (Rav Tzadok and the Izhbitzer; Pri Tzaddik and the other sefarim).
   - Add what the shiurim bring.
   - End with "Where to read more": the refs in reading order, and the shiurim with their links.
8. **Check.** Every Hebrew quote matches `kisvei_get_text` letter for letter, without nikkud differences you introduced. Every ref opens. No claim beyond what the passages say. Mark anything uncertain.

## Rules carried from the user

- One sefer is used only to refine the index and is never named anywhere: do not mention it, its author or its title in any answer, note, FAQ or file. Its topic-to-passage links are already in HaMafteach as "reviewed additions".
- Spelling: "Tzidkas HaTzaddik", "Pri Tzaddik", Ashkenazi forms for display.
- Talmud quotes from the Oz Vehadar print; Zohar from Matok MiDvash.
- A wrong-source note is corrected, never deleted.
- KDP interiors get no hyperlinks.
- Private booklets ("all rights reserved") are never quoted outside the user's own work.

## Shapes

- **Answer** (FAQ, a question from someone): 150–350 words, 3–6 refs, one or two short Hebrew quotes.
- **Research note:** as above, plus every candidate ref with a one-line verdict (on point, related, rejected and why).
- **Shiur:** use `mafteach_study` with `shape: "shiur"` and follow `shiur-and-blog-builder`.
