# Blueprints: dissertation & academic-work agents

## Ground rules to state to the user up front (briefly, once)
1. **Follow your institution's AI-use policy** (and your supervisor's expectations) - it decides what's allowed and
   what must be declared. If unsure, ask your supervisor/module leader before building.
2. Design agents as **research assistants, analysts, verifiers and critics - not ghostwriters.** The argument,
   analysis choices and prose are the student's. This is also better engineering: critique and verification are where
   agents are most reliable and least risky.
3. **Never let an agent introduce sources.** Every citation must trace to a file the user mounted or to a source the
   agent verified via a tool. The user still opens and checks each reference personally.
4. **Participant/confidential data:** don't upload identifiable data. Managed Agents isn't ZDR/HIPAA-eligible and sessions
   persist until deleted. Get ethics approval covering AI tooling, anonymise first.
5. **Audit trail vs privacy:** sessions are fully logged. `archive` (or download the event history) keeps a record of
   what the agent did - useful if you must evidence your process. `delete` removes everything, including outputs.
   Decide per project; download outputs first either way.
6. If the user has a course- or module-specific skill (rubric, required structure), load it too and mount its rubric /
   structure requirements as files for the agents below.

## Shared building blocks
- Environment: `limited` networking, `packages={"apt":["poppler-utils"],"pip":["pymupdf","pandas"]}` when reading PDFs
  (test whether the built-in `read` tool handles a sample PDF; if not, the agent uses `pdftotext`/PyMuPDF via bash).
- Mount sources as files: `/sources/<author-year>.pdf`; rubric as `/rubric.md`; style guide as `/style.md`.
- Deliverables written to `/mnt/session/outputs/` (markdown/xlsx/csv) -> `download_outputs()`.
- Small budget per session (`budget_usd=1-3`). Model: Sonnet for reading/notes, Opus for synthesis/critique - test both.
- One reusable **skill** for your citation style (e.g. Harvard/Cite Them Right rules) so every agent formats the same way.

---

## Agent A - Source reader (literature notes)
**Job:** turn each mounted paper into a structured note tied to your research question.
**Inputs:** PDFs, `research_question.md`. **Tools:** built-ins only (disable web). **Output:** `notes/<source>.md`.
System prompt seed:
```
You are a careful research assistant for a dissertation student. For each source in /mnt/session/uploads/sources/,
write a note to /mnt/session/outputs/notes/<file-stem>.md with: full reference details AS PRINTED in the document
(mark anything not stated as "not stated"), research question/aim, method & sample, key findings, limitations,
relevance to the student's research question (see research_question.md), and up to 3 short verbatim quotes with page
numbers. Rules: use ONLY the mounted document; never supply details from memory; if a page number is unclear write
"page unclear"; never invent or "complete" a reference. Flag low-confidence readings explicitly.
```
**Rubric (for Outcome):** every note has all sections; every quote appears verbatim in the source; no field filled from outside the document.

## Agent B - Synthesis mapper
**Job:** read all notes -> theme matrix (sources x themes), agreements/contradictions, gaps, suggested structure for the
review *as questions/observations*, not paragraphs. **Inputs:** notes files (from Agent A) + research question.
**Output:** `synthesis.md` + `matrix.xlsx`. Prompt rule: "Point to notes by filename; do not add sources; label
inferences as inferences."

## Agent C - Reference verifier (highest-value, lowest-risk)
**Job:** check each entry of your reference list actually exists and matches (authors, year, title, journal, DOI) and
flag style inconsistencies. **Inputs:** `references.md` (+ style skill). **Tools:** `web_fetch` with
`allowed_domains=["doi.org","api.crossref.org","api.openalex.org"]` (web tools ignore environment networking - the
allow-list is the control). **Output:** `verification.md` table: entry | status (verified / mismatch / not found /
cannot verify) | evidence URL | suggested correction | formatting issues.
Prompt rule: "Never mark 'verified' without a fetched record that matches. Never guess DOIs. Uncertain -> 'cannot verify'."

## Agent D - Draft critic (feedback, not rewriting)
**Job:** evaluate a chapter draft against the marking rubric and your supervisor's comments.
**Inputs:** `draft.md|docx`, `rubric.md`, `supervisor_comments.md`. **Output:** `feedback.md` with, per rubric
criterion: current level (evidence quoted from the draft), what's missing, the 3 highest-impact fixes; plus
paragraph-level flags (unsupported claims, weak signposting, logic jumps, over-long sentences, word-count vs limit).
Prompt rules: "Quote the student's text as evidence. Do not rewrite passages except a single illustrative sentence
per issue. Do not add claims or citations. If the rubric is ambiguous, say how you interpreted it."
**Outcome rubric for the feedback itself:** all criteria covered; each judgement cites text; fixes are specific & ordered.

## Agent E - Data analyst (survey/quant)
**Job:** reproducible analysis of *anonymised* datasets. **Environment:** `packages={"pip":["pandas","scipy",
"statsmodels","matplotlib","openpyxl"]}`. **Inputs:** `data.csv`, `codebook.md`, `research_questions.md`.
**Output:** `analysis.py` (reproducible), `tables.xlsx`, charts (png), `methods_notes.md` (assumptions, tests chosen and why,
data cleaning log). Prompt rules: "State every assumption. Log every row/column dropped and why. Report effect sizes
and CIs, not only p-values. Do not test hypotheses you weren't asked to test. If a test's assumptions fail, say so."
Ask the user to sanity-check the method choices with their supervisor; the agent shows work, the student decides.

## Agent F - Weekly planner (scheduled)
**Job:** each Monday, read `progress_log.md` (mounted or via a memory store with `read_write`) and produce a
week plan against your deadline: remaining chapters, word counts, risks. Use a **deployment** (cron, UTC or non-DST
window) with a $0.50 budget. Keep it deterministic and short.

---

## Suggested build order for a dissertation workflow
1. Agent C (verifier) - immediately useful, easiest to trust, low risk.
2. Agent D (critic) - iterate on chapters with rubric-based feedback.
3. Agent A -> B (reader -> synthesis) for the literature review phase.
4. Agent E when data arrives (after ethics + anonymisation).
5. Agent F once you have a stable routine.

## Common failure modes to design against
- Fabricated or "completed" references -> forbid; verify with Agent C; user checks every source.
- Quotes with wrong page numbers -> require "page unclear"; user spot-checks 10%.
- Rubric drift (agent invents criteria) -> mount the official rubric verbatim, quote it back.
- Over-reliance -> use agents for critique and verification more than generation; keep your own voice.
- Data leakage -> anonymise before upload; delete sessions when done if data is sensitive.
