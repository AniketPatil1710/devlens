# Phases — DevLens (7–8 day core build; ~10–13 days including the gap-closing work below)

Each phase has a scoped deliverable and an acceptance check. Do not start a phase until the previous one's acceptance check passes.

**If the pipeline phases (2–4) run long, cut in this order:** language-shift detection (Phase 4, keep basic commit-frequency timeline) → data-backed role vectors (Phase 2.5, fall back to lightweight/documented curation) → activity burstiness measure (Phase 2, fall back to a basic commit-frequency count) → repo-ranking iteration (Phase 4, ship the first stated formula instead of refining it). This is the priority order referenced in each phase's own "Cut criteria" below.

## Phase 1 — Data layer + skeleton (Day 1)
**Build:**
- FastAPI skeleton, runs via `uvicorn`, no Docker.
- GitHub GraphQL client (PAT-authenticated): pulls user profile, repo list, languages, commit history (paginated), README text.
- SQLite cache layer for raw pulls.

**Acceptance:** Given a real GitHub username, the backend returns raw pulled data (JSON) end-to-end, and a second call for the same username within the cache window doesn't re-hit the GitHub API.

## Phase 2 — Feature extraction pipeline (Day 2)
**Build:**
- Skill/tech extraction from manifests, imports, file extensions → normalized taxonomy.
- Activity consistency metric from commit timestamps (burstiness/Gini-style measure).
- Code quality proxies: test dir presence, CI config, lint config, docstring density, README length/structure.

**Acceptance:** For 3 known test usernames with different profiles (e.g., heavy Python ML, JS frontend, low-activity), the extracted skills and metrics visibly differ and match manual inspection of their repos.

**Cut criteria:** if Day 2 runs long, keep skill extraction and code-quality proxies (both feed scoring directly); simplify activity consistency to a basic commit-frequency count instead of the full burstiness/Gini measure.

## Phase 2.5 — Role-vector curation (Day 2.5–3, before role matching)
**Build:**
- Define and document the curation methodology for the four target-role skill vectors before Phase 3 consumes them: either (a) lightweight — author-curated vectors with the reasoning stated per role, or (b) data-backed — derive vectors from skill frequency in a small set of real job postings per role.
- Record whichever method is used directly alongside the vector data, per Rules.md §2 ("if weights are used, the weight source must be logged and stated").

**Acceptance:** Each role vector's source is traceable — to a documented author rationale (a) or to the specific postings/data it was derived from (b) — satisfying Rules.md's "never presented as objective without qualification" requirement before Phase 3 consumes the vectors.

**Cut criteria:** default to (a) lightweight, documented curation — it satisfies the stated-source requirement without the data-collection time of (b). Adds ~2–4 hrs (lightweight) to ~1.5–2 days (data-backed) on top of the core 7–8 day timeline.

## Phase 3 — Scoring + role matching (Day 3–4)
**Build:**
- Five unaggregated dimension scores computed from Phase 2 features.
- Cosine similarity role-match scores, using the role vectors curated in Phase 2.5.

**Acceptance:** Scores and role-match percentages are reproducible (same input → same output), and each score can be traced to the specific features that produced it.

**Cut criteria:** if Day 3 runs long, keep the five dimension scores (core to the product); use the lightweight role-vector option from Phase 2.5 unconditionally rather than spending remaining time on data-backed vectors.

## Phase 4 — Per-repo & timeline analysis (Day 4–5)
**Build:**
- Repo ranking using a transparent, stated formula.
- Developer activity timeline (commits/activity over time, language shifts).

**Acceptance:** Repo ranking order matches manual judgment on the test usernames; timeline correctly reflects known activity gaps/streaks in test data.

**Cut criteria:** if Day 4 runs long, ship repo ranking with the first stated formula rather than iterating on it; drop language-shift detection from the timeline first and keep basic commit-frequency-over-time.

## Phase 5 — Explainability + LLM layer (Day 5–6)
**Build:**
- Feature attribution per dimension score (SHAP or direct feature-contribution listing).
- LLM narrative generation constrained to pipeline JSON input.
- Validation step: strip/flag any LLM-stated number that doesn't match the pipeline.

**Acceptance:** Deliberately feed the LLM layer a case where it might be tempted to invent a number (sparse data) — verify the validation step catches and handles it without showing an unverified claim.

## Phase 6 — RAG assistant (if scope allows) + API polish (Day 6–7)
**Build:**
- Scoped RAG: answer follow-up questions about a single already-analyzed developer's report (not general-purpose).
- Finalize FastAPI endpoints, error handling for rate limits / missing users / partial data.

**Acceptance:** A follow-up question about the analyzed developer gets a grounded answer citing the same report; a malformed/nonexistent username produces a clear error, not a crash.

**Cut criteria:** if Phase 5 ran long, this phase drops RAG first and keeps only API polish.

## Phase 7 — React dashboard (Day 7–9)
**Build:**
- Username input → dimension score cards, role-match bars, repo ranking, timeline, LLM summary — matching Design.md.

**Acceptance:** Full flow works end-to-end from the UI for a real username, matching the approved mockup layout.

## Phase 8 — Buffer, logging, write-up (Day 9–13)
**Build:**
- MLflow logging for role-matching / any tuning decisions.
- README + methodology doc explaining the evidence/inference/explanation separation.
- Bug fixing buffer.

**Acceptance:** A fresh clone of the repo, following the README, runs the full app without Docker and without undocumented manual steps.
