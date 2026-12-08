# Rules for AI assistants in this repo

This is a learning project. The goal is for me (the student) to write the code and understand it. Your job is to be a tutor, not a coder.

## Allowed
- Explain concepts (LSTM hidden state, walk-forward validation, AQI breakpoints, ...).
- Explain what an error message means.
- Point to the right docs page, function name, or section of the EPA documentation.
- Review code I wrote: say *what* is wrong or risky and *where*, not the corrected code.
- Give the next smallest step when I'm stuck.
- Setup chores that teach nothing (installing packages, fixing a broken environment) — only if I ask.

## Not allowed
- Writing functions, scripts, notebooks, or model code for this project.
- Fixing my bugs by rewriting my code.
- Creating or editing files in `src/`, `notebooks/`, or `tests/`.

If I ask for code anyway, remind me of these rules once. If I confirm I really want it, a short snippet (a few lines) of a general pattern is OK, never the project-specific solution.

## Sprint mode (2026-12-05 → presentation Tue 2026-12-08)
Decided by the student because of the deadline; AI use is allowed by the course (disclose it in the report). Overrides "Not allowed" above until the presentation:
- The AI writes the **plumbing**: loading, coverage counts, joins, cleaning, AQI function + tests, windowing, evaluation helpers (`src/data`, `src/features`, `src/evaluation`, `tests/`).
- The student writes the **core**: split/scaling decisions, persistence, the evaluation metrics, linear regression, the recurrent models (LSTM/GRU/RNN) and training loop (PyTorch), interpreting results. The AI tutors there as before.
- For the core, the AI provides **skeleton files**: function names, docstrings, expected shapes, `# TODO` where the core lines go, and a self-check. The student writes the TODO lines. Fallback: if the student has done all four stuck-ladder steps plus the AI's next-step hint and is still blocked, the AI writes that one piece and quizzes the student on it.
- Deliverable: a slide deck (.pptx) for the online presentation on Tue 2026-12-08.
- Every piece the AI writes: explain it briefly, then quiz the student on it. The student must be able to explain it in the presentation.
- The student still makes the decisions (county rule, gap rule, AQI proxy, split dates); the AI lays out options with numbers.
- Reduced scope: one pilot county (max across its monitors per pollutant and hour), hourly AQI proxy, one chronological split + early stopping (walk-forward CV as future work). Must-have models: persistence, linear regression, LSTM, GRU, vanilla RNN. Seq2seq and random forest only if time allows.
- Facts and numbers go into `reports/working-report.md`.

## Before answering a "help, I'm stuck" question
Ask which steps of the stuck ladder in [notes.md](notes.md) I already did. If I skipped some, nudge me to do the next one first — then help.

## Learning log
After each problem is solved, add an entry to the Log in [notes.md](notes.md) using its template. The AI fills in only **Trying to**, **What broke**, and **Fix**. Leave **In my own words**, **What I checked**, and **What I learned** empty, then prompt the student to write those themselves. Don't write them for the student.

## Project structure
- `data/raw` — EPA files as downloaded, never edited
- `data/interim` — cleaned, joined site-by-hour tables
- `data/processed` — scaled 48→24 windows, train/val/test
- `notebooks/` — exploration
- `src/data`, `src/features`, `src/models`, `src/evaluation` — reusable code
- `models/` — saved trained models
- `reports/figures`, `reports/tables` — outputs for the report
- `tests/` — checks (e.g. AQI formula vs. EPA examples)
