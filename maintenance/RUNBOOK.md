# Quarterly update runbook (Sabbath School + Mission)

Run by a scheduled task. Goal: when the next quarter's Adult Sabbath School lessons and Youth and Adult
Mission Quarterly stories are published, add them to the Bible Study app (iPhone/GitHub Pages version and
the claude.ai artifact) without anyone asking.

## Where things live
- Repo: `lcrh-finance/bible-study` (branch `main`, served by GitHub Pages at https://lcrh-finance.github.io/bible-study/).
  The repo root is the iPhone (PWA) version.
- Artifact (web version): slug `1de9e360-188c-404c-9124-32a365d49760`. Its page source is `maintenance/app-index.html`
  (differs from the repo `index.html`: it has the AI helper, no offline bar, no service worker). Data files are identical.
- Quarter data modules: `maintenance/quarters/YYYY-QQ.py` (QQ = 01..04). `2026-04.py` is the model to copy.
- Builder: `python3 -I maintenance/build_ss.py maintenance/quarters/YYYY-QQ.py .` writes `ss/answers.json`,
  `ss/summaries.json`, `ss/mission.json` (keeps the latest 2 quarters). Exits 1 on any unresolvable Bible reference.
- Test: `python3 maintenance/check_app.py . YYYY-MM-DD` (fakes the date; must print `errors: none`).

## Which quarter
Quarters start on the Sabbath on or before 1 Jan / 1 Apr / 1 Jul / 1 Oct. Target = the next quarter if it starts
within 40 days, otherwise the current one. A quarter is complete when its module has all lessons (usually 13) in
`W`, a `STORIES` entry for every Sabbath, every Sabbath of the quarter in `MISSION`, and answers in `L` for every lesson.
If complete: change nothing, report "nothing to do", stop.

## Sources (read with WebFetch; the shell cannot reach these sites)
- Lesson outlines: `https://ssnet.org/lessons/{yy}{a|b|c|d}/less{01..13}.html` (a = Q1 … d = Q4). Gives title, dates,
  "Read for This Week's Study" texts, memory text, day titles, the daily questions.
  (The official reader sabbath-school.adventech.io is a JavaScript app and returns nothing to WebFetch.)
- Mission stories: `https://adventistmission.org/mission-awareness/mission-quarterlies/youth-and-adult/articles`
  (newest first) and each story at `.../articles/{slug}`. Confirm each story's printed date; one story per Sabbath,
  13th Sabbath story last. Overview: `https://adventistmission.org/mission-plus/mission-promotion/for-sabbath-school/youth-and-adult-mission-quarterly`.
- If a source is not yet published, add what is available, publish, and stop; the next run continues.

## Copyright rules (strict)
The Study Guide and Mission Quarterly are © General Conference. Never copy their sentences. Day titles, lesson
titles, story titles and Bible references are fine. Questions are paraphrased. Summaries, answers, takeaways and
discussion questions are written fresh in plain English; Bible quotations use the KJV (public domain).
Mission summaries: 3–4 sentences retelling the story in your own words, plus one-line point and any Thirteenth
Sabbath project mentioned.

## Content standard (match 2026-04.py)
- `W[n]['lesson']`: title, memory (label), texts (labels like "1 Kings 18:38-39"; split non-contiguous verses),
  brief (3–5 sentences), days (5 × [day, official day title, one-sentence summary]), takeaway, discuss (3 questions).
- `STORIES[date]` (date = the Sabbath the story is read): slug, title, country, place, summary (90–170 words: background,
  turning point, outcome), point, verse (a fitting KJV reference you choose), reflect (2 questions), offering ("" if none),
  facts (country statistics from the story page's sidebar, or ""), optional note. Write it, then check it sentence by
  sentence against the story page and fix every overstatement before building.
- `MINFO`: division, countries, projects (one line per Thirteenth Sabbath project).
  Optional `note` (shown in small print) for anything uncertain, e.g. a date conflict on the source site.
  Lesson n is studied Sabbath–Friday and discussed on the following Sabbath; that Sabbath's story goes with lesson n.
- `MISSION`: every Sabbath date of the quarter → [slug, title, country].
- `L[n]`: title, memory, days {2..6: 2–3 dicts(q, refs, a)}; answers 60–150 words, Scripture-based, Adventist
  in doctrine, citing texts; mark reflection questions "Possible response:".
Order of work: MISSION + STORIES + W first (build, test, publish, push), then L (build, test, publish, push again).

## Release steps
0. Verify before building: re-fetch each lesson page and each story page and check every summary sentence
   (names, numbers, dates, which texts and people each day covers) against it. Fix anything unsupported; use `note`
   for genuine conflicts on the source site. Do not rely on one WebFetch answer for a date; confirm it on the story page.
1. `python3 -I maintenance/build_ss.py maintenance/quarters/YYYY-QQ.py .` (must not print UNRESOLVED).
2. `python3 maintenance/check_app.py . <a date inside the new quarter>` and a date in the last week of the old quarter.
3. In `sw.js`, bump `const V='bible-study-vN'` by one.
4. Commit as `lcrh-finance <lcrh-finance@users.noreply.github.com>`, then `git -c push.negotiate=true push origin main`.
5. Artifact: get_artifact for the version, then publish_files (patch mode) with `ss/answers.json`, `ss/summaries.json`,
   `ss/mission.json` (and `maintenance/app-index.html` as `index.html` only if app code changed).
6. Report in 3–5 lines: quarter title, lessons and stories added, anything still missing, links.
Never delete or overwrite other files; never change data for other quarters except via the builder's pruning.
