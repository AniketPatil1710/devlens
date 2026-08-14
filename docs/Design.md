# Design — DevLens

## 1. Design principles
- **Evidence-first**: every number on screen should feel traceable, not decorative. No number appears without a label explaining what produced it.
- **Flat and quiet**: no gradients, no heavy shadows, no decorative chrome — the data is the interest, not the UI.
- **Unaggregated by default**: the five dimension scores are never merged into one composite visual. Keep them visually separate (card grid or radar, not a single meter).

## 2. Theme
- **Base surfaces**: white/light neutral background, subtle card surfaces one shade darker than page background (light mode); standard dark-mode inversion for a dark theme toggle (stretch goal, not MVP-required).
- **Accent color**: one accent (blue) reserved for interactive elements and primary data bars — not spread across every chart.
- **Semantic colors**: green for strong/positive signal (e.g., high role match), amber for moderate, muted gray/red only for genuinely low or missing data — used sparingly, not as a rainbow across every metric.
- **Borders**: hairline (0.5px) dividers between list rows and card edges; no heavy borders.

## 3. Typography
- Sans-serif throughout (UI, not editorial content) — one font family for headings and body.
- Headings: medium weight, sentence case, no all-caps.
- Body/metric labels: regular weight, 13–14px for labels, 20–24px for primary numbers (dimension scores, match percentages).
- Two weights only (regular + medium) — avoid heavy/bold weights, which fight with the "evidence, not marketing" tone.

## 4. Layout (dashboard)
Top to bottom, matching the approved mockup:
1. **Header**: username input + analyze action.
2. **Identity strip**: avatar/initials, username, basic profile stats (repo count, join year).
3. **Dimension scores**: grid of 5 cards (technical depth, engineering activity, code quality, collaboration, project impact) — each with a label, a number out of 100, and a thin progress bar. Radar/pentagon chart is an acceptable alternative to the card grid if it reads more clearly at a glance; pick one and use it consistently, don't mix both.
4. **Role match**: horizontal bar per target role (Data Scientist, ML Engineer, Applied ML Engineer, AI Engineer), percentage shown at the end of each bar.
5. **Strongest repositories**: ranked list, each row showing repo name, primary language, one-line reason (e.g., "tests, CI, docs present"), and a score.
6. **Timeline**: activity-over-time chart (commit frequency by week/month), showing consistency visually.
7. **Summary card**: LLM-generated narrative, visually distinct (tinted background card) so it reads clearly as "explanation" rather than another data panel — this separation reinforces the evidence/inference/explanation split from Rules.md.

## 5. Component conventions
- **Score cards**: label (muted, small) above a large number, with a thin horizontal progress bar underneath — no color-coding by "good/bad" at the dimension level, since dimensions aren't inherently good or bad without role context.
- **Role-match bars**: color reflects relative strength (e.g., green for the strongest match, accent blue for others) so the primary recommendation is scannable in under a second.
- **Repo list rows**: no card-per-repo; a simple bordered list keeps the section dense and scannable rather than bulky.
- **Icons**: used sparingly, only where they aid recognition (search, sparkle for the AI summary) — not decoratively on every element.

## 6. What to avoid
- No single "score out of 100" as the headline number — it re-introduces the arbitrary-weighting problem the scoring rules explicitly avoid.
- No stock dashboard clichés (donut charts for single percentages, gauge/speedometer widgets) — bars and simple grids communicate the same information more honestly.
- No color used purely decoratively; every color on the dashboard should map to a meaning (accent = primary data, green = strong match, muted = neutral).
