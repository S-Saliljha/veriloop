# Next steps (written by the reviewer session; the code session reads, never edits)

Last updated: 2026-11-16 11:20 IST. Older rulings were cleared after review; their
outcomes are in docs/WORKLOG.md, results/HISTORY.md and the "Done" list below.

## Standing rule: the work log (owner's instruction, 2026-11-14)
* At the start of every message from the owner, read this file and `docs/WORKLOG.md`.
* After every change (code edit, test run, command, commit, results), append an
  entry to `docs/WORKLOG.md` before replying: time (IST), one-line summary,
  files touched, exact commands, outcome, commit hash, anything half-done.
  Append only. Log failed attempts and dead ends too.
* Quote commit hashes only from `git log` output, never from memory (on 11-14 a
  summary quoted `fc4a06f`, which does not exist; the real commit was `d542fde`).

## CI FIX FIRST (2026-12-01 17:35): one test fails on a fresh clone; do this BEFORE the onboarding guide below
GitHub run #1 (commit 61aa1af): 268 passed, 1 failed, 11.5 min on Linux. ruff steps passed. The pytest step failed, so the
later "judges on every benchmark" step never ran on Linux (unverified).
Failing test: `tests/test_indicators.py::test_indicators_on_recorded_e2_folder_skip_route_b_and_use_listed_mutants`.
Cause (read from the log, not guessed): `veriloop/indicators.py:55` (`folder_indicators`) reads
`<recorded path>/kill_matrix.json`, and the recorded path in the committed `results/1118-101140_campaign` is the author's
ABSOLUTE WINDOWS path `C:\Users\jhash\Desktop\Veriloop\VeriLoop_v1.1\veriloop\runs\rr_arbiter\1118-101626_campaign_dev`.
On GitHub that path does not exist, and `runs/` is git-ignored (only five uart_tx killaudit folders are tracked), so the
file is missing there too. Locally it passes only because the author's untracked `runs/` folder exists.
Required, in this order:
1. **Find out first, report in WORKLOG:** which `kill_matrix.json` files does this test (and any other test or offline
   tool) read through a recorded `runs/...` path; are copies of them committed anywhere (`git ls-files | grep kill_matrix`);
   how big are the missing ones; do other tests/tools read a recorded absolute path (grep results.json files and `veriloop/`
   for `C:\\Users`/`jhash`; list them, do not fix those beyond this test unless the same code path is involved).
2. **Make path lookup portable (code change, small):** when a recorded path does not exist, resolve it by its last two
   components (`<design>/<folder>`) under the repo's `runs/`; if still missing, look for a committed copy. Do NOT edit the
   committed results files (frozen, sealed): the fix is in the reading code only. Add a test for the fallback (a recorded
   Windows-style path that resolves to a temp folder).
3. **Make the data exist on a fresh clone:** if the missing kill matrices are small (JSON only, no `mutants/` or `work/`
   folders), commit just those `kill_matrix.json` files and add narrow `.gitignore` exceptions like the killaudit ones, so the
   test checks real recorded data on a fresh clone. If they are large, instead make the test `pytest.skip` with a message
   naming the missing folder, ONLY when the folder is absent, and say so in WORKLOG. Never delete the test, never loosen its
   assertions. Prefer the commit route.
4. **Prove it the way CI will see it:** `git clone` the repo (local path) into a scratch folder, `pip install -r
   requirements.txt` in a clean venv if feasible (else the same Python), and run `python -m pytest -q
   tests/test_indicators.py` there, then the full suite once. The fresh-clone run must show 269 passed (or 268 passed + 1 skipped
   only if step 3 took the skip route). The earlier fresh-clone checks only ran the SEAL check, which is why this was missed.
5. **Check the unrun CI step on a fresh clone too:** run the "judges on every benchmark" loop exactly as written in
   `.github/workflows/ci.yml`, in that clone.
6. `ruff check` / `ruff format --check` clean; `timeout-minutes` can drop from 120 to 60 (Linux took 11.5 min; keep a comment).
   Commit ("fix: indicators read recorded kill matrices portably; CI on a fresh clone"), log, do NOT push. The owner pushes
   and checks the GitHub run. No number, frozen text, seal or design file changes.
Answer to the code session's 17:27 entry: its option (a) (commit the needed matrices + path fallback in `indicators.py`) is the
ruling; (c) skip only if (a) is impossible because the files are large. `ci_failure.txt` in the repo root is the owner's scratch
file: do not commit it (the owner deletes it).
Onboarding guide (135735c) reviewed 2026-12-01: approved, no changes.

## Onboarding guide: docs/ADDING_A_DESIGN.md, proven on a worked example (2026-12-01 17:20)
Owner's request: someone else (with permission) should be able to run VeriLoop on a design other than the four. Today
nothing tells them how. Write the guide AND prove it by following it yourself on a tiny new design. No API calls, no
change to designs/, results/, seals, RESUME or any number.

**E1. The worked example: `examples/updown_counter/`** (NOT under designs/, so baseline, golden-reference, CI loops and
every frozen number are untouched; check first that no command globs designs/ in a way that would pick it up, and that
the code accepts a design folder outside designs/; if it does not, stop and report instead of changing code).
  * 8-bit up/down counter: ports clk, rst_n (active low), en, up, load, load_val[7:0] -> count[7:0], wrap (one-cycle
    pulse when count passes 255->0 or 0->255). Priority: reset > load > en. About 30 lines of RTL.
  * `spec.md` with requirements R1..R5 in the same style as apb_timer's; `design.json`; a self-checking testbench that
    follows the nonce/PASS protocol (copy the structure of `designs/apb_timer/tb/apb_timer_tb.sv`, min_checks >= 500);
    `props/updown_counter.props` with 5-8 reference asserts (one at least with `$past`, one with a helper register) and
    the covers the judge needs. No assumptions file (not a bus), no bugs/repair plan (optional level, documented only).
**E2. Run every command in the order the guide gives, and keep the real output.** At least: `check`, `sim`, `formal`
  (all reference asserts PROVEN, covers reached), `mutants` / qualification to build and seal the manifest (dev and
  held-out split), `killmatrix` (testbench and reference properties on held-out), and one gate run of a props file
  through the same gate the model's replies go through. Use the subcommand names and flags as they really are in
  `veriloop/__main__.py` (read them; do not guess). Note every place where something was not obvious or failed; each one
  becomes a line in the guide's "Pitfalls" section.
**E3. `docs/ADDING_A_DESIGN.md`**, written from E2, in plain words, every term defined once:
  1. What VeriLoop can and cannot take (single clock; Yosys/Icarus-readable Verilog/SV subset; formal must close within
     the 600 s limit, so small blocks; properties over ports + up to 4 helpers; no unbounded delays or sequence operators).
  2. Three levels of use, with what each needs: (L1) generate assertions and see which are true: spec, RTL, design.json,
     testbench; (L2) score them: + reference properties + sealed mutants; (L3) full experiment: + spec_v2 worked
     examples (route D), + .assume file for bus interfaces, + realistic bugs, repair plan, ablation props (repair, weak judge).
  3. The folder layout and every design.json field, explained, with the counter's file as the example.
  4. The testbench contract (nonce plusarg, the exact PASS line, min_checks, why exit code 0 is not enough).
  5. Step-by-step commands for L1 and L2 with the counter, each with its real (shortened) output from E2.
  6. L3 in outline only, pointing at apb_timer's files as the reference (spec_v2 examples + `spec-examples`;
     `.assume` + its sha256 in design.json + covers; `bugs-check`; repair plan). Say these were not re-run for the counter.
  7. The model-call step (`gen-sva` / `campaign`) with the needed environment variable, marked "needs an API key; not run
     in this guide".
  8. Pitfalls (from E2), plus the known ones: the Windows 260-character path limit, time-limit fall-backs near 600 s,
     BOUNDED is never scored, a model-written `assume` is refused.
**E4.** Add one line to README (Repository section + a sentence under "Reproduce": "To add your own design, see
  docs/ADDING_A_DESIGN.md") and one line to docs/README.md. Add `examples/` to README's repository tree.
**E5.** Run `ruff check` and `ruff format --check` (clean), and the tests that touch design loading (full suite not
  needed unless code changed; no code should change). Log in WORKLOG; commit (guide + example + README lines + WORKLOG);
  push is the owner's (`git push`). The reviewer reads the guide and the example before the owner pushes.

## Tidy-up T0-T8 reviewed (2026-11-30 16:00): approved; finish T9-T10 with three additions
Read: WORKLOG 11-29 16:23 to 19:08 and commits 10855b0..6d0910e. Approved as done, including the two judgment calls:
ignoring E501/E731/E741 in pyproject (with the comment) instead of 236 noqa lines, and pinning ruff==0.17.6 in CI.
The AST comparison for the format commit (0 differences) is exactly the right proof; keep its numbers in the T9 entry.
1. **Stray folder.** `results/1129-185700_rescore/` is untracked in the repo (an interrupted T9 rescore?). Move it to the
   scratchpad like T0's, and say in WORKLOG what it was.
2. **CI time limit.** pytest took 23-63 min here and the CI job allows 45 (`timeout-minutes: 45`), so the first push may
   fail on time alone. Do two things: (a) run `python -m pytest -q -p no:cacheprovider --durations=20` as the T9 run and
   paste the 20 slowest tests into WORKLOG; (b) set the job's `timeout-minutes` to 120 with a comment giving the measured
   local times. Do NOT mark or skip tests; the owner wants the full suite in CI.
3. **NEXT_STEPS is now tracked.** The reviewer keeps editing it; the code session still never edits it. When committing
   T9/T10, include the reviewer's current NEXT_STEPS.md as it is (no edits), so the pushed copy is up to date.
Then T9 (same results after: pytest 269, seals 0 broken, rescore 79/344 with the diff against T0 shown) and T10 (secret and
privacy scan, counts). Commit, do not push. Then the owner creates the GitHub repo and pushes.

## Tidy-up for GitHub (2026-11-29 16:45): make it look professional WITHOUT changing any behaviour or number
Owner's decisions (2026-11-29): keep the BITS e-mail in history (no rewrite: RESUME cites ~40 commit IDs); keep the
process files public (the AI-integrated process is part of what the project shows); licence MIT.
Do the 4 documentation fixes of the 2026-11-29 16:30 section FIRST and commit them. Then the steps below, in order.

**Hard rules.** No change to: any number, the frozen text of docs/RESUME.md, anything under designs/, any committed
results folder's content, seals, cassettes, the v2.0 tag. No file is moved or renamed if any doc cites its path
(RESUME cites docs/WORKLOG.md and docs/ITERATIONS.md; HISTORY cites runs/uart_tx/*_killaudit600). One commit per step,
so each diff can be read alone. If a fix is not purely mechanical, do not make it: list it in WORKLOG instead.

**T0. Baseline before touching code** (alone on the machine; record all outputs in WORKLOG):
  (a) `python -m pytest -q` pass count; (b) the seal check (verify_seals.py, 4 designs) -> 0 broken;
  (c) two offline reproductions, outputs saved to a scratch folder outside the repo:
      `python -m veriloop rescore results/1123-213337_campaign` (must give 79/344) and
      `python -m veriloop helper-cap results/1123-213337_campaign results/1124-000551_campaign --cap 8 --no-kill`
      if such a flag exists; if not, only the rescore. T9 repeats exactly these and they must match.
**T1. Licence and identity.** Add `LICENSE` (MIT, "Copyright (c) 2026 Shreyanshu Salil Jha"). Set, for THIS repo only,
  `git config user.name "Shreyanshu Salil Jha"` (the e-mail stays as it is). Do not touch old commits.
**T2. `pyproject.toml`.** Project metadata (name veriloop, version 2.0.0, description = README's first line,
  requires-python = the lowest version CI and the owner's machine both run, licence MIT, dependencies = requirements.txt),
  `[tool.pytest.ini_options]` (testpaths = tests), and ruff config: line-length 120, target the same Python,
  lint rules `select = ["E", "F", "W", "I"]`. Keep requirements.txt (README uses it).
**T3. Formatting commit.** `pip install ruff`; `ruff format veriloop tests` (whitespace/quotes only by construction).
  Commit alone: "style: ruff format (no behaviour change)". Add that commit's full hash to a new `.git-blame-ignore-revs`
  (commit that file in T4) so `git blame` skips it. Run pytest; it must pass with the T0 count.
**T4. Lint commit.** `ruff check veriloop tests --fix` for the safe autofixes (import sorting, unused imports), then by hand
  only: unused variables (F841), `== None` / `== True` (E711/E712), bare `except:` -> `except Exception:`. Anything else
  ruff reports: leave, add a per-line `# noqa: <code>` only if the code is intentional, and list the rest in WORKLOG.
  `ruff check` must end clean. pytest again, same count.
**T5. Module docstrings.** Every file in veriloop/ starts with a 1-3 line docstring saying what the module does (many
  already do; add only where missing, change no code). `route_c.py` and `distinguish.py`: the docstring says "Built and
  tested; not used for any reported number (route C was dropped, see results/HISTORY.md)". Same note in README's
  Repository section.
**T6. .gitignore consistency.** runs/ is ignored but 10 files under runs/uart_tx/*_killaudit600/ are tracked (HISTORY cites
  them). Add after `runs/`: a comment line and `!runs/uart_tx/` + `runs/uart_tx/*` + `!runs/uart_tx/*_killaudit600/`
  (or the simplest equivalent that `git check-ignore -v` confirms). Also ignore `ledger/*.lock` if any lock file exists;
  keep `ledger/spend_cerebras.jsonl` tracked (it has no key; it documents the spend).
**T7. Indexes for a visitor.**
  * `results/README.md`: one table, every committed results folder -> one line of what it is -> the RESUME section that
    cites it, or "superseded (HISTORY <date>)", or "not cited". Built by script from the folder list + grep of RESUME and
    HISTORY, then read by eye.
  * `docs/README.md`: one line per doc. Group "Results and design" (RESUME, ARCHITECTURE, STUDY_GUIDE, RUNNING_CAMPAIGNS,
    JUDGE_ESCAPES, lessons/) and "How it was built" (WORKLOG = the code session's change log; NEXT_STEPS = the reviewer's
    rulings, newest first; V2_SPEC / V3_SPEC = build specs; ITERATIONS; CLAUDE.md at the root = the code session's
    standing rules). Factual, no adjectives; the owner writes any personal framing himself.
  * Commit NEXT_STEPS.md, V2_SPEC.md and V3_SPEC.md as they are (they stay at their paths).
**T8. CI.** In `.github/workflows/ci.yml` add `pip install ruff` + `ruff check veriloop tests` + `ruff format --check
  veriloop tests` before pytest. Add apb_timer to the "judges on every benchmark" loop only if its run time on this machine
  (measure it) fits the 45-minute job with pytest; otherwise leave it out with a comment giving the measured time.
  (CI cannot be proven green until the owner pushes; say so in WORKLOG.)
**T9. Same results after.** Repeat T0 (a)-(c) exactly. pytest count equal; 0 broken seals; the rescore output
  byte-identical to T0's except timestamps/durations (show the `diff`). Any other difference: stop and report; do not commit.
**T10. Secret and privacy scan before any push.** `git log -p --all` piped to a search for key shapes (`gsk_`, `nvapi-`,
  `csk-`, `sk-`, `Bearer `, `api_key=`) and for the owner's personal (non-BITS) e-mail; also search every cassette for an
  `Authorization` field. Report counts (expected 0). Do NOT push: the owner creates the GitHub repo and pushes
  (`git push -u origin main && git push --tags`) after the reviewer reads T1-T10.

## Documentation pass reviewed (2026-11-29 16:30): approve after 4 small fixes, then commit
Checked against RESUME 1-11 and the folders: every headline number matches; golden split 25 induction / 10 PDR verified
from golden.json; 4 assumes + 4 covers; Cerebras pacing 13 s; freeze 99b6f53 + tag v2.0 confirmed.
1. README "Headline numbers": "The reference properties kill 12/12, 25/25 and 41/43" is in the wrong order for the table
   (uart_tx, rr_arbiter, apb_timer). Write "25/25 (uart_tx), 12/12 (rr_arbiter) and 41/43 (apb_timer)".
2. STUDY_GUIDE part 0 pitch: replace "a weak test environment let up to 20% wrong fixes through where the full one let none"
   with "a weak test environment accepted wrong fixes (4 of 20 for one model) where the full one accepted none". A
   percentage on n = 20 invites a statistics question the owner should not have to defend in the first 30 seconds.
3. STUDY_GUIDE part 2 helper example (`helper last_load ...`): run it through the gate (`sva_subset`) with one assert that
   uses it, on apb_timer's ports; if it passes, add "(accepted by the gate)"; if not, replace it with a helper taken from
   a real accepted reply and name the sample.
4. README "Weak judge" line: add "gpt-oss on Groq 0/18 (v1)" so all four weak-judge counts appear, as in RESUME 10.2.
Then commit README.md, docs/ARCHITECTURE.md, docs/STUDY_GUIDE.md, docs/WORKLOG.md (one commit, after the tag; do NOT
move the v2.0 tag: it marks the frozen numbers, docs may follow it). Not pushed. After that the build phase is DONE:
no new experiments unless the owner asks.

## Section 11 approved (2026-11-28 15:30): FREEZE it; then the final documentation pass
* Run 5 (`results/1127-114001_helpercap`) reviewed: Nemotron s6 now computed (29/43, unchanged); "not computed" fix in
  place; fresh-clone seal check 0 broken; time-label correction entry present. The reviewer's 11-26 wording ("models
  naming internal registers") was wrong: those names are the models' own over-cap helpers; section 11 states it correctly.
1. Replace section 11's header/status ("DRAFT ... not frozen") with "FROZEN (date, commit)", HISTORY entry, commit.
   Tag the repository `v2.0` (annotated tag, message: frozen v1 + v2 + APB results; sections 1-11 of docs/RESUME.md).
2. **Final documentation pass, for the owner's study phase** (no new experiments):
   * README.md: what the project is, the four designs, the judge, the three experiments (SVA, routes A/B/D + split;
     repair with full/weak judges), the headline numbers with folders, how to reproduce (commands), and what is NOT claimed.
   * docs/ARCHITECTURE.md: add the v2/v3 pieces (grammar v5 helpers/ranges, sealed assumptions, term splitting, the
     example oracle and route D, the network guard, truncation handling, spend ledger) with one diagram of the data flow.
   * docs/STUDY_GUIDE.md: a top-down study order (judge -> SVA subset compiler -> formal -> mutation -> LLM routes -> repair
     -> results), and a list of the 15 questions an interviewer is most likely to ask, each answered in 3-5 lines with a
     pointer to the file and result folder. Include the honest weaknesses (same author wrote specs/RTL; small n; 2 models).
   The reviewer reads all three before they are committed.

## After the power outage (2026-11-27 11:50): helper-cap run 4 is INCOMPLETE; redo it, then finish section 11
Checked by the reviewer: git is healthy (no lock files; `git fsck` clean); code compiles. Run 4
(`results/1126-230808_helpercap`, started 23:08 IST on 11-26) wrote its report, but **the second kill matrix (Nemotron
s6, the only sample whose recovered properties include asserts: 2) was cut off at 21 of 43 mutants**
(`runs/apb_timer/1126-231009_hcap` has no kill_matrix.json), and results.json has no `heldout_cap` for s6.
**The report still prints s6 "with cap 8: 29/43"**: that is the recorded route-A value, not a computed one.
Do, in order:
1. Tool fix: when a sample's matrix was not computed, `helper-cap` must print "not computed", never fall back to the
   recorded score, and the pooled line must say which samples are missing. Add a test.
2. Delete the incomplete folder (never committed; log it as interrupted by the outage), and re-run the same command
   into a new folder, alone on the machine. It is offline and takes minutes.
3. WORKLOG: a correction entry. The entries headed "2026-11-26 17:38 IST" were written at about 23:08 IST (the clock read
   UTC). Read the clock in IST from now on.
4. Add `*.py text eol=lf` to .gitattributes (Python files are not sealed; `veriloop/__main__.py` currently shows 923
   changed lines of which 9 are real). Re-run the seal checks after it, as before.
5. Commit the helper-cap tool, its tests, the new results folder and the docs. Then rewrite section 11's sensitivity bullet
   from the new numbers and send the section for the final read. Provisional reading from run 4 (to be confirmed by the
   re-run): raising the cap to 8 recovers few proven properties (gpt-oss 3 of 10 re-gated, all covers; Nemotron 3 of 14) and
   changes no completed held-out score, so the APB gap is mostly the models, not the grammar.

## Review of the APB campaigns and RESUME section 11 (2026-11-26 20:40)
All runs reviewed from the log and summaries (A1-A4, B1-B4, C1, C2): clean, commands posted first. Before freezing
section 11, three changes and one cheap offline analysis:
1. **The missing explanation: the grammar's helper cap.** The reviewer tallied the properties dropped at the gate
   after both fix rounds in the APB samples: the most common reason by far is "too many helper registers; at most 4"
   (13 drops), then names of internal registers (`ctrl_reg`, `last_status`, `prev_timer_value`) and `$past` of a
   whole expression. The APB's state is internal and visible only through bus reads, so a property must SHADOW the
   registers, and the reference properties need exactly 4 helpers (the cap) to do it. Add to 11.2 "Where the gap
   comes from": first-try gate rejections per sample (gpt-oss 0-24, Nemotron 0-18), drops after fixes by reason (with
   counts per model), and the sentence "the 4-helper cap of grammar v5 (fixed before this design existed) binds on a
   register-based design; the reference fits it only by combining reset and write conditions in each helper".
2. **Offline sensitivity analysis (no API, labelled, never the headline):** for every APB sample of both models, take
   the properties dropped ONLY for the helper cap (with their helpers), re-gate them with the cap raised to 8, golden-check
   them and re-score held-out with route-A kept + these. Report "with a helper cap of 8 (sensitivity; not the grammar used)":
   per sample and pooled, plus how many dropped properties became proven. That answers "is the gap the grammar or the model?".
   If few of them prove, say so: then it is the model.
3. **Fix 11.4:** the kill-mode PDR limit is NOT part of the sealed environment; it is already 600 s since 2026-11-17 (all
   designs). Say: "the near-limit checks are at the 600 s limit; raising it further would be an environment change for every
   design and was not done".
4. **Add the union of k** to 11.2: gpt-oss route D 24/43 = 56%, Nemotron 34/43 = 79% (route A 14/43 and 34/43).
Then the reviewer re-reads section 11 and it is frozen. After that: README/STUDY_GUIDE refresh for the owner's study phase.

## Freeze + plan reviewed (2026-11-23 21:35). Post the APB campaign commands and estimates.
* Frozen bugs (seal 401412ee...), repair plan (14 full / 10 weak; weak-blind: RB_APB_1, RB_APB_2, RB_APB_3,
  LOR_007_L26): approved. Note for HISTORY: the weak judge misses 3 of the 8 realistic bugs, all priority or
  state-machine corner cases, the same pattern as the other designs.
* **Stop the recurring line-ending churn** (again: `results/1123-211414_apb_bugcheck/bugcheck.json`). Restore that
  file, then add a `.gitattributes` with `*.json text eol=lf`, `*.md text eol=lf`, `*.sv text eol=lf`, `*.props text eol=lf`,
  `*.assume text eol=lf` in its own commit. **Check first that it does not change the stored bytes of any sealed file**
  (RTL, manifests, bugs, plans): run the seal and hash verifications after adding it, and log the result. If any seal
  would break, scope the rule to `results/**` and `docs/**` only.
* Then post the two APB campaign commands with token/time estimates (item 3 below) and wait for the owner's go.

## APB realistic bugs reviewed (2026-11-23 21:20): approved; freeze, plan, then the APB campaigns
The reviewer read all 8 diffs against the reference: good, varied and realistic. Priority corner cases
the spec names (RB_APB_1 LOAD write loses to reload at expiry, 7 lines; RB_APB_2 clear beats set; RB_APB_8
CTRL write loses to the one-shot stop, 5 lines), a missing FSM transition (RB_APB_3 one-shot never stops), the
classic partial address decode (RB_APB_4 `paddr[3:2]`), a forgotten reset (RB_APB_5 LOAD), an ungated
interrupt (RB_APB_6) and a protocol-phase bug (RB_APB_7 prdata driven in the setup phase). 3 multi-line.
1. `results/1123-210435_apb_bugcheck/bugcheck.json` shows as modified, but only its line endings changed
   (`git diff --ignore-cr-at-eol` is empty): restore it (`git checkout -- <file>`), never commit that.
2. Freeze the 8 bugs (hash on normalised text, as for the others), then the repair plan for apb_timer
   (eligibility under `full` and `weak_ablation` = `ablation_no_counting`; 6 dev mutants by the usual rule;
   assumptions applied in every check). Log the eligibility table (how many cases the weak judge can't see).
3. Then the two APB campaigns, each with commands and a token/time estimate posted BEFORE running, owner's
   go each, one at a time, alone on the machine:
   * SVA, final v2 form: grammar v5, spec_v2.md, whole mode, budget 20,000, 8 samples per model
     (gpt-oss on Cerebras, Nemotron on NVIDIA), then the split rescore and route D on all 8; held-out kill
     rate per sample, pooled and union of k; indicators: define one for APB from the DEV split only
     (e.g. "priority corner captured" or "counting captured"), and log the dev mutant list BEFORE computing.
   * Repair (Q1 form): both models, both judges, budget 20,000, 3 attempts.
4. Then the APB section of RESUME.md (section 11, draft for review).

## APB examples and seal reviewed (2026-11-23 21:10): go for P4b (realistic bugs, DRAFT for review)
The reviewer re-derived every example by hand from the spec: E1 (count 2,2,1,0 at edges 5-8, expiry at 8, flag/irq
and reload from 9, reads 1 / 1 / 0 at edges 7, 9, 11), E2 (one-shot: enable cleared from 8, CTRL read 8'h04 at 9,
flag cleared from 12), E3 (pslverr only at the unmapped access edges 5 and 7, LOAD still 8'h5A), E4 (LOAD write at the
expiry edge wins: count 9 at 8, read 8'h08 at 9, flag still set), E5 (interrupted write: LOAD reads 0 after reset).
All correct. Seal, weak-judge freeze and the full suite (263) noted. Next: P4b for apb_timer as in item 5 below
(5-8 realistic bugs, none a mutant duplicate; DRAFT for the reviewer; then the repair plan).

## Baseline check for the APB timer (2026-11-23 20:15): approved; seal after two steps
Reviewed: assumptions file (M2/M3 reset escape correct; `reach_reset_after_setup` cover REACHED: the
interrupted-transfer case is provably possible), assumptions in every equivalence path (12 tests), spec changes.
Baseline `results/1123-185708_baseline`: 86 valid mutants (43 dev / 43 held-out: the 40-60 target is met),
2 equivalent, 2 stillborn; reference properties 24/24 PROVEN, non-vacuous; testbench PASS (160,008 checks).
Testbench 86/86, reference properties 83/86, ablation `no_counting` 56/86 (65%).
Rulings:
1. **The 3 reference-property escapes (count/enable/flag reset to 1; CRP_016_L48 dev, CRP_017_L49 and
   CRP_020_L52 held-out) stay UNFIXED, documented.** Same decision as the UART on 2026-11-13: the gap is
   R1's second sentence ("after reset the registers hold 0 until written"), which no reference property
   checks because the registers are only visible through reads. Patching after seeing held-out escapes
   would make the reference's held-out score non-blind. The full judge is unaffected (the testbench kills
   all 86). Add the three rows to docs/JUDGE_ESCAPES.md and a HISTORY line: "third design, same lesson:
   reset behaviour needs its own checks".
2. **Before sealing: write spec_v2.md examples E1-E5 now** (as approved at P2, each tagged with its
   requirements) and run `spec-examples`. They are written from the spec and checked against the RTL, so
   they are an independent spec-vs-RTL check: if one fails, decide whether the EXAMPLE or the RTL is wrong,
   by the spec text, and log it. Only fix the RTL BEFORE sealing (after sealing the RTL is frozen).
3. The full test suite once; log the count.
4. Then **seal** the manifest (log the seal hash), and freeze the weak judge = `ablation_no_counting`
   (approved; it was written before any APB bug existed).
5. Then P4b for apb_timer: 5-8 realistic bugs (not duplicates of any mutant), logged as DRAFT for the
   reviewer; the repair plan after the reviewer's check.

## REVIEW GATE P2 (APB timer spec): approved with changes (2026-11-21 21:10)
Section 10 corrections verified; FROZEN v2 confirmed. The spec is strong: every output defined at every edge
(fixes the UART's reset gaps by design), and the simultaneous-event priorities (LOAD/CTRL write at expiry,
set-wins over a STATUS clear, one-shot clears enable) are requirements, not implementation details. Changes:
1. **The master rules M2 + M4 contradict each other when reset falls after a setup edge** (M2: the next edge
   must be an access edge; M4: no `psel` while `rst_n` is low). As formal assumptions that silently forbids
   "reset during a transfer", which is legal and realistic. Answer to question 1: **no M5; instead let reset
   abort a transfer.** M2: after a setup edge, the next edge is an access edge OR `rst_n` is low. M3: likewise,
   stable OR `rst_n` low. In the assumptions file: `(psel && !penable) |=> (!rst_n || (psel && penable))`, and
   the same `!rst_n ||` escape for the stability rule. Add a reach cover "reset falls right after a setup edge"
   so the case is proven reachable. Add one sentence to the spec: "a transfer interrupted by reset has no effect".
2. Question 2 (VALUE writes ignored, no error): **keep it simple, as written.**
3. Question 3 (examples): **yes, E1-E4 as planned, each tagged with the requirements it covers**, plus
   **E5: a write interrupted by reset has no effect** (R1). Chosen from the requirements now, written after the
   reference RTL exists, checked by simulation, never chosen by looking at mutants. Examples illustrate; they are
   not a test suite: don't add more.
4. Question 4 (sizes): fine. If valid held-out mutants come out below 40, report it; don't add RTL to inflate it.
5. Question 5, and wider: **the sealed assumptions must apply to EVERY formal step for this design**: the golden
   check of model properties, the reference-property proofs, the kill matrices, the equivalence checks that build
   and seal the mutant manifest (otherwise a mutant that differs only under illegal master behaviour is counted
   "valid" and can never be killed by a property that respects the protocol), and repair equivalence. Add a test
   per path: a mutant/candidate that differs only when the master breaks M3 is EQUIVALENT under assumptions.
   Simulation: the testbench's master must obey M1-M4 (checked by the assumptions as assertions in simulation).
6. Spec notes, check this sentence: "the count is 0 at t+N+1, the flag is 1 at t+N+2" (LOAD = N written at t,
   enable already 1). By R5/R6: count N at t+1, N-1 at t+2, ..., 0 at t+N+1; expiry at edge t+N+1 sets the flag
   visible at t+N+2. Consistent; keep it as the worked example E1.
Then P3: RTL, testbench, reference properties (+ ablation set), baseline, mutants; STOP before sealing for the
reviewer's baseline check.

## Review of RESUME section 10 (2026-11-21 11:20): five corrections, then FREEZE v2, then Q2 (APB)
Good draft: traceable, bounds and caveats right; the gpt-oss plausible-but-wrong hand check is thorough
(different family from Gemma's: R5 timing, not R2 capture). Correct these, then mark section 10 "FROZEN v2
(date, commit)":
1. **Route B's accounting is NOT open.** It was fixed on 2026-11-14 (`2b99906`, rescore `06eb8af`). Remove
   "accounting issue still open" in 10.1 and 10.4. Say instead: route B is reference-informed (its
   counterexamples come from the reference), so it is reported in the v1 sections and not in this one; v2's
   reference-free feedback is route D.
2. **R6 on the arbiter is "No starvation"**, not "back-to-back" (that is the UART's R6). Fix the bullet in 10.1.
3. **All 4 of Gemma's plausible-but-wrong repairs WERE hand-checked**, in v1 (section 4 of this file: same
   `tx <= tx_data[0]` change in all 4; the full judge rejects 4 of 4, `results/1116-114703_posthoc_full_judge`).
   Replace "the other two are not hand-checked" in 10.2 and 10.4 with that reference.
4. **gpt-oss on Groq weak judge = 0/18** (the frozen v1 section 4 and the committed report agree). The
   reviewer's "0/17" was an older count from before the quota re-run. Remove the "to reconcile" notes.
5. **10.3, first row, describes the select-after-call bug wrongly.** What happened: the gate ACCEPTED
   `$past(tx_data, 5)[0]`; the compiler emitted it unchanged; Yosys failed with a syntax error, so the
   property ended as TOOL_ERROR. In all 3 Nemotron E0 uart_tx samples that was the frame property with the
   CORRECT capture timing, so Nemotron E0 uart_tx read 23% (17/75); Vivado XSim then showed the form is not
   legal SVA, so the gate now REJECTS it with a teaching message; with the gate-fix round re-asked, Nemotron
   E0 uart_tx is 75/75 (the 13% replay was a floor caused by the replay rule). Folders/commits as cited.
After the freeze: copy section 10's key table and the arbiter-vs-UART finding into the claude.ai project doc
(the reviewer will do that), then start Q2 (APB timer) at P1, stopping at the spec review (P2) before any RTL.

## Review of R3 + Q1 (2026-11-20 21:15). Before Q2: four small items, then the RESUME v2 draft.
* R3 reviewed (`results/1120-120216_v3_summary`). Headline for v2 SVA (held-out, per-sample pooled):
  uart_tx route D: gpt-oss 191/200 = 96%, Nemotron 200/200 = 100% (every sample 25/25); arbiter route D:
  gpt-oss 58/96 = 60%, Nemotron 48/72 = 67% (union of 6 = 12/12). R6 stays unchecked in almost every
  sample; reset priority captured: gpt-oss 0/8, Nemotron 2/6. Good report.
* Q1 reviewed (commands posted first; clean). Full judge: gpt-oss 34/37 = 92% (0 truncations at
  20,000), Nemotron 33/35 upper / 33/37 lower; weak judge: gpt-oss 19/20 with **1 PLAUSIBLE_INCORRECT**
  (uart_tx ROR_003_L52, 3rd attempt), Nemotron 20/20, 0.
Items, in order:
1. **Hand-check gpt-oss's PLAUSIBLE_INCORRECT** exactly as Gemma's were (diff against the reference;
   what it fixed; what new difference it introduced; does the full judge's testbench and properties reject
   it, post-hoc and labelled). Is it the same "capture vs live data" family? Write it in HISTORY.
2. Fix the repair-compare header ("reply budget 4,800 for both" is wrong for the Q1 rows: per-folder
   budget/provider from each folder's results), regenerate `results/q1_combined.md` into a NEW file.
3. Full suite once (after v3_summary and Q1 code changes); log the count.
4. Then the "v2 results" section of docs/RESUME.md (v1 stays frozen): SVA (route A / split / route D /
   union, both models, n, CIs, folders, commits; the arbiter-vs-UART contrast; the dropped arms and why),
   repair Q1 (both models, both judges, compared with P5 with provider/budget labelled; the plausible-but-
   wrong counts per model: Gemma 4/20, gpt-oss Groq 0/17, gpt-oss Cerebras 1/20, Nemotron 0/20), and the
   tooling bugs found and fixed in v2 (select-after-call gate bug, kill limit, budget/provider, alias bug).
   REVIEW before anything else. Then Q2 (APB timer).

## Owner's decision (2026-11-20 10:05): after R3, run REPAIR with the v2 models, then build the APB timer
Status check: the repair campaign (P5) ran on fifo, rr_arbiter, uart_tx with gpt-oss on Groq (budget
4,800, 7 truncations, all uart_tx) and Gemma. **Nemotron has never done repair, and gpt-oss's repair
numbers are capped by the Groq budget.** The APB timer does not exist yet (Phase 2 P1-P3 not started).
Plan, in order, after R3 and the RESUME v2 draft:
**Q1. Repair with both v2 models on the three existing designs (same frozen plans, both judges).**
  * Models: `cerebras:gpt-oss-120b` and `nvidia:nvidia/nemotron-3-ultra-550b-a55b`, reply budget 20,000
    for both (labelled; repair prompt r2, 3 attempts, one run per case, as P5). Same frozen
    repair_plan.json files, so the cases and judges are identical to P5.
  * gpt-oss first (estimate before running: ~57 case-runs x up to 3 calls; give tokens and $), then
    Nemotron (free, slow: probably overnight). One at a time, alone on the machine.
  * Report with the existing repair-report/repair-compare: per judge (full / weak): solved (with bounds
    if anything truncates), PLAUSIBLE_INCORRECT of visible passes, RESET_ONLY, infra; split realistic vs
    mutant and single- vs multi-line. Compare with P5 (gpt-oss Groq 4,800 and Gemma), labelled as
    different provider/budget.
**Q2. Phase 2: the APB timer**, as already specified in the Phase 2 section below (P1 assumption support,
  P2 spec, reviewer reviews the spec BEFORE any RTL, P3 TB/reference props/baseline/mutants sealed, P4b
  realistic bugs reviewed before freezing, repair plan frozen). Then run, with both v2 models:
  the SVA pipeline in its final form (E2 config: grammar v5, spec with checked examples, whole mode,
  route A + split + route D, 8 samples per model; held-out kill rate, union of k, indicators) and the
  repair campaign (both judges). Overrides P4's old model list (Gemma is dropped; budget 20,000).

## Review of R2 steps 1-5 (2026-11-20 09:55). Let step 6 finish; then R3 and close the SVA part.
* Reviewed from the log; clean runs, commands posted before running, as required.
* gpt-oss, n = 8 (E2 config): uart_tx route A 163/200 = 82% -> route D 191/200 = 96% (the bad draws
  s3/s4 6 -> 25); data-path indicator 7/8 -> 8/8. Arbiter 54/96 -> 58/96 (small, one sample).
  Splitting adds nothing after route D. Nemotron E2more: arbiter 2 of 5 TRUNCATED at 20,000 (18.7k and
  20k hidden reasoning): leave them as infrastructure, don't re-sample (report the count; note that
  the arbiter makes Nemotron think far longer than the UART does). uart_tx route A 80% -> +split 93%.
* **Before R3, fix the indicators alias undercount** you flagged (route-D identical sets judged once must
  count for every sample they stand for). Add a test.
* R3 summary as specified (n = 8 per model and design; route A, A+split, D, D+split; per sample, pooled,
  union of k; indicators; coverage; golden failures; infra; spend).
* **Decision on the paused items: E3 (per-requirement) and route C are DROPPED for v2.** Reason, for
  HISTORY: the analysis showed sampling noise beats prompt-level changes, and two method changes now
  explain the UART (split and route D) while the arbiter's failures are logic errors that none of the
  input changes moved; E3 is another input change and route C is another reference-informed route
  (like B). Both stay documented as built-but-not-run (code and tests remain).
* After R3: draft "v2 results" for docs/RESUME.md (a new section; v1 stays frozen), every number with n,
  CI, folder and commit. The reviewer checks it. Then the owner decides about the APB timer (Phase 2).

## REVIEW GATE D: approved with one wording fix (2026-11-19 11:05). Then M, then R2 (owner's go).
* Oracle audit (`results/1119-100458_oracle_audit`): **0 proven properties fail any example in every
  sample**, so the example oracle has no false alarms (the key soundness check). Recall: it catches ~63% of
  golden-failed uart_tx properties (17/27) and ~27% of arbiter ones (21/79). Put both in HISTORY.
* Rendered arbiter request (gpt-oss s0) reviewed: catches are correct by the spec (`$onehot(grant)` fails
  at E1 edge 2 where grant = 0, should be $onehot0; `$past(req) != 0 |=> |grant` fails at E2 edge 5, an
  off-by-one: should be |->). No RTL, miter names or mutant ids (checked). Fix: the sentence "Rows of
  Example E1 from edge 2 to edge 2" doesn't match the table, which (correctly) also shows the look-back
  edge 1. Write "Rows of Example E1, edges 1 to 2 (the property's window, including the edges it looks
  back at)".
* Then M1-M3 (indicators from dev mutants: log the chosen dev ids BEFORE computing anything), then R2:
  5 more samples per model per design in the E2 configuration, then route D on all 8 samples per model
  (gpt-oss on Cerebras, Nemotron on NVIDIA, one at a time, alone on the machine). Give the owner the
  commands and a time/cost estimate first. Then R3 (summary).

## REVIEW GATE S: approved (2026-11-19 09:50). Continue with D (route D), then M and R.
* Spot-checked by the reviewer: E1 Nemotron uart_tx s0. The original `a_r5_frame` was off by one
  (`|=> ##1 (tx == 0 ...)` puts the start bit at t+2..t+5 instead of t+1..t+4), so the whole property
  failed. Its parts `a_r5_frame__t4` (`|-> ##6 tx == accepted_data[0]`) and `__t5` (`##7`) check data
  bit 0 at t+6 and t+7, which ARE inside bit 0's window (t+5..t+8): correctly proven, and they read the
  model's helper `accepted_data` correctly. property_text output is valid. Approved.
* Reading for HISTORY (add if not there): splitting turns the UART's bad draws into usable samples
  (v1 Gemma s0 7 -> 18, E1 gpt-oss s0 6 -> 18, E1 Nemotron s0 5 -> 22 of 25), i.e. it attacks exactly
  the bimodality: the per-sample mean rises, the union of k barely moves. It does nothing on the arbiter
  because the arbiter's failed asserts are single-term logic errors (137 of 138 unsplittable): wrong
  ORDER/STARVATION logic, not a wrong late cycle. Route D (arbiter examples E1-E4) is the remedy to
  test there.
* Next: D1-D8 (route D), stop at REVIEW GATE D (one rendered request per design).

## NEW DIRECTION (2026-11-18 15:15): follow docs/V3_SPEC.md. E3 and route C are PAUSED.
Owner approved the reviewer's analysis (input changes don't beat sampling noise; long properties are
deleted whole; route A gets no correctness feedback). Build in the order of docs/V3_SPEC.md: S (term
splitting, offline) -> U (union of k) -> D (spec-example feedback, leak-free) -> M (measurement) -> R
(runs). Stop at REVIEW GATE S and REVIEW GATE D.
Reviewed since 10:05: audit of old kill matrices at 600 s = 0 changed outcomes (so the four uart_tx
data-bit misses are genuine, not a time-limit artifact: say so in HISTORY). E2 gpt-oss: uart_tx 19, 25,
25 with only ~2 golden failures per sample (vs 4-11 before): the clearest mechanism-level sign so far
that the spec examples help on uart_tx; arbiter 3, 9, 7 (still noisy).

## Review of E2 Nemotron (2026-11-18 10:05)
* Reviewed from the log: clean run (0 truncations, 0 infra, 0 fall-backs). uart_tx 72/75 (25, 22, 25):
  recovered from E1's weak sample. Arbiter 20/36 with a very wide spread (11, 7, 2 of 12): s0 is the best
  arbiter sample of any arm; s2 kept only 2 asserts. Report the spread, not just the pooled 56%.
* In E5, check specifically whether arbiter s0 kills the 3 line-34 reset-pointer mutants (the arbiter E1
  example shows rotation from reset). If yes, say so with the pre-registration note (examples fixed
  before that gap was found).
* Order: let the kill-matrix audit finish ALONE (it's running now); log it; then **go for E2 gpt-oss**.

## Review of E1 gpt-oss (2026-11-17 22:05): go for E2, Nemotron then gpt-oss
* Reviewed from the log: 0 truncations, 0 infra, 0 near-limit, 0 fall-backs (clean run). gpt-oss E1 =
  E0c on the arbiter (23/36 both) and slightly lower on uart_tx (46 vs 52 of 75), within the sample
  spread. Same conclusion as Nemotron: **v5 (helpers + ranges) did not improve either model.** Note
  for HISTORY: helpers/ranges were used rarely (helpers only in uart_tx, 1 per sample; ranges only in
  one gpt-oss uart_tx sample), so E1 mostly measures "the longer v5 rules text", not the features.
  The E5 report should show kill rates of properties that USE a helper/range vs those that don't.
* **Go for E2** (spec v2 examples, grammar v5, whole): Nemotron first, then gpt-oss, one at a time,
  alone on the machine. Short look after each.
* Reminder: the old-matrix fall-back audit (13:40 item 3) is still open; run it when no arm is running
  (e.g. overnight after E2), alone on the machine.

## Review of E1 Nemotron (2026-11-17 20:15): continue with gpt-oss E1 as pre-registered
* Reviewer checked the 6 arbiter s0 gate drops ("unbalanced parentheses") against the raw answers:
  GENUINE model errors, not a gate bug. response_0: 18 '(' vs 17 ')' in a nested `? :` chain;
  fix 1: balanced, but the helper `req_valid = |req;` lacks its `when` clause; fix 2: 19 vs 18 again.
* Reading for HISTORY/ITERATIONS (careful wording): for Nemotron, E1 (v5 grammar + helpers) did
  not improve on E0 (arbiter 7/12 x3 vs 9/12 x3; uart_tx 5, 25, 25 vs 25 x3). The v5 prompt led it to
  more ambitious constructs (helper-based R5 order properties with long ternary chains), and those
  failed more often (syntax, then golden). That is a legitimate result of the experiment:
  "more expressive grammar is not automatically better; it can tempt a model into more complex,
  more error-prone properties". Do NOT change the prompt or grammar in response (tuning on these
  results would break the pre-registered ladder); E2/E3 run as planned.
* Add one cheap diagnostic to E5's report (no held-out use): per arm and model, first-try gate
  rejections, properties lost after both fix rounds, golden failures, and helper/range usage. It shows
  whether v5's extra syntax costs more than it gives.
* **Go for E1 gpt-oss** (Cerebras, 20,000), alone on the machine. Then stop for a short look.

## Review: Nemotron E0 re-ask (uart_tx 75/75) and E0c (2026-11-17 17:20). Go for E1.
* **Nemotron uart_tx 25/25 in all 3 samples: verified by the reviewer.** Each sample's kept set now
  includes the frame property, PROVEN by PDR (unbounded) on the reference (evidence.json in each
  `runs/uart_tx/1117-13*_nemotron*/golden_formal`). Its timing is exactly R5: start t+1..t+4, bit i at
  t+1+4(i+1)..t+4(i+2) with `$past(tx_data[i], k)` depth growing by one per edge, stop t+37..t+40,
  `!busy` at t+41. It kills all 4 data-bit mutants no v1 sample ever killed.
  **Consequence for HISTORY/ITERATIONS: the "both models make the same $past mistake" finding is
  model-specific (gpt-oss and Gemma in v1), not universal: a larger reasoning model with a 20,000
  budget writes it correctly.** Report the three uart_tx numbers for Nemotron E0 together:
  23% (original, with our gate bug), 13% (replay floor), 100% (fix round re-asked) and say why.
* **Gate message check:** if the new message literally says "write $past(tx_data[0], 5)" for every
  design, change it to be built from the offending text (e.g. `$past(tx_data, 5)[0]` ->
  "write $past(tx_data[0], 5)"; `$past(req, 2)[3]` -> "write $past(req[3], 2)"), so no design-specific
  example appears for another design. Add a test. (No re-run needed: for uart_tx the derived message is
  the same text.)
* E0c reviewed from the log: 0 truncations at 20,000 (the budget fix worked), route A arbiter 23/36,
  uart_tx 52/75; route B separate. Good.
* **Go for E1** (grammar v5 + helpers, spec v1, whole), ONE model at a time, each alone on the machine,
  kill limit 600 s: Nemotron first, then gpt-oss (owner gives each go). After each: ITERATIONS entry
  and stop for a short look.
* Tonight (no API, alone): the fall-back-survivor audit of old kill matrices and the 600 s re-runs
  (item 3 of 13:40). Not while an arm is running.

## Review of the three fixes and the E0 replay (2026-11-17 13:40)
Fix 1 reviewed: deciding by XSim was right. XSim REJECTS `$past(x,5)[0]`, so it is not legal SVA and
the gate now rejects it with a teaching message; corpus rebuilt from all runs (1,035 accepted before,
3 uncompilable = exactly the 3 Nemotron frame properties; 1,032 after, 0 uncompilable). Token-aware
pacing: good. Full suite 224. Correction to the reviewer's 07:00 wording, for HISTORY: Nemotron's
frame property had the right timing but INVALID syntax; our bug was accepting it, which cost the
model the gate-fix round in which it would have been told to write `$past(tx_data[0], 5)`.
Rulings:
1. **Approved: re-ask the gate-fix round for the 3 Nemotron uart_tx samples** (3 small requests, each
   with only the CURRENT gate's error messages, exactly the pipeline's own fix step; the first answers
   are kept as recorded). It is a new answer for one round, forced by our gate change, not a re-draw
   of a sample, so it is allowed. Label the result "E0 (route A, fix round re-asked after the gate
   fix)" and keep the 13% replay as the recorded lower bound. Then golden check + held-out + dev, alone
   on the machine. Report all three numbers (23% original with our bug, 13% replay lower bound, the new one).
2. **Approved: E0c (gpt-oss at 20,000, alone on the machine) after 1.**
3. **New, from the idle-machine timing (uart_tx: 5 near-limit checks and 3 PDR fall-backs with nothing
   else running): the 120 s kill-mode PDR limit is too short for long uart_tx properties.** A
   fall-back to bounded checking can turn a real kill into a miss, and this is not load any more.
   * Kill-mode PDR limit 120 -> 600 s for all future kill matrices (the mutant manifest and its
     equivalence budget are separate and stay untouched).
   * List, for every committed kill matrix (v1 and v2), the mutants that survived after a fall-back.
     If there are any, re-run those matrices offline at 600 s overnight (no API), alone on the
     machine, into NEW folders, and report every changed number in HISTORY. v1's frozen numbers are
     updated only through a dated HISTORY entry and a RESUME "corrections after the freeze" section.
   * This doesn't block E0c/E1: their matrices simply run at 600 s from now on. Write the limit
     in every report header.

## Review of arms E0b + E0 (2026-11-17 07:00): STOP before E1. Three fixes first.
**1. GATE BUG (ours) hid Nemotron's best uart_tx property: fix it first.** In all 3 Nemotron
uart_tx samples, exactly one property ended as TOOL_ERROR: the long frame property
(`a_r3_r5_frame`, `a_r5_frame_timing`, `a_r5_frame`). The reviewer read s0's: it has the CORRECT
capture timing that every v1 sample got wrong (`$past(tx_data, 5)[0]` ... `$past(tx_data, 8)[0]`,
then `$past(tx_data, 9)[1]` ..., a depth that grows by one per edge), but it writes the bit-select
AFTER the call: `$past(tx_data, 5)[0]`. The gate accepted it; the compiler emitted it as is; Yosys
failed with "syntax error, unexpected '['" (`runs/uart_tx/1116-224559_gensva_nemotron-3-ultra-550b-a55b_s0/
golden_formal/assert_a_r3_r5_frame/sby/sby.log`). Same class as the 11-14 `->` bug: **the gate
accepted what the compiler can't compile**. So Nemotron's uart_tx 23% is depressed by our bug.
Do:
  a. Decide by tool, not by opinion: write `$past(x, 5)[0]` (and `$past(x)[3]`, `$past(x,2)[7:4]`) in a
     native-SVA probe and run it in Vivado XSim. If XSim accepts it, the gate ACCEPTS it and the parser
     rewrites `$past(SIG, N)[SEL]` into `$past(SIG[SEL], N)` (same meaning for a constant select).
     If XSim rejects it, the gate REJECTS it with: "a bit-select after a sampled function is not
     allowed; write $past(tx_data[0], 5)". Same rule for $rose/$fell/$stable/$changed. Log which.
  b. Tests: the gate cases above; the differential test gets a leaf with the new form (if accepted).
  c. **Rebuild the gate corpus from ALL runs, including the v2 runs, and run the sweep**: every
     property the gate accepts must compile. Log before/after counts, as on 11-14.
  d. HISTORY entry (with the s0 property quoted and the Yosys error).
**2. Kill matrices must never run while another campaign runs.** E0b's uart_tx held-out matrix
ran during the Nemotron campaign: 39 near-limit checks and 6 PDR fall-backs, and the survivors
after fall-back include 3 of the 4 always-missed data-bit mutants. Rule from now on: arms run ONE
AT A TIME (no parallel campaigns), and no kill matrix runs while another heavy job does.
**3. gpt-oss reply budget for the whole v2 ladder: 20,000 (the same as Nemotron).** E0b had 2 of 6
answers cut off at 6,000 (5,339 and 5,997 hidden-reasoning tokens). The 6,000 budget only existed
because of Groq's 8k cap, which no longer applies on Cerebras (32K output allowed). This is decided
from truncation (infrastructure), not from any score. Bonus: both models then have the SAME
budget, which removes the budget confound between them. Cost stays small (gpt-oss only uses the
tokens it needs). E0b is re-run at 20,000 as **E0c** (`--arm E0c ... --max-tokens 20000 --feedback 3`);
E0b stays as a recorded run (it shows what the 6,000 budget did) but is not the ladder baseline.
Order now:
  (i) fix 1 (a-d), full suite;
  (ii) offline replay rescore of E0 Nemotron into a new folder with the fixed gate (no API: route A
      replay, label-set rule as before; the fixed property needs no new request if the gate now
      accepts it; if it rejects it, it is "gate-rejected, no fix round (replay)") on a quiet machine;
  (iii) E0c gpt-oss (owner's go), alone on the machine;
  (iv) then E1 for both models, one at a time.
Log each in ITERATIONS. The v1-vs-E0b "provider effect" question waits for E0c (one budget).

## Smoke tests reviewed: go for the first arms (2026-11-16 22:00)
Cerebras preset, pacing (13 s), spend ledger and guard, and both smoke tests reviewed: OK.
Key handling is right (loaded into the process, never printed); the accidental staging of the
reviewer's files was caught and undone, and logged. Important confirmation for HISTORY: the
real E2 uart_tx prompt is 3,272 tokens, so even the "shrink to <= 1,950" Groq plan would have
had to cut ~1,300 tokens; moving off Groq's free tier was necessary, not just convenient.
Order now (the owner gives the go for each run):
1. Full suite once (as ruled before the first arm); log the count.
2. **E0b gpt-oss on Cerebras** (`--arm E0b --grammar v4 --spec spec.md --mode whole --feedback 3`)
   and **E0 Nemotron on NVIDIA** (`--arm E0 --grammar v4 --spec spec.md --mode whole --max-tokens 20000
   --timeout 1800`). They use different providers, so they may run at the same time.
3. After both: log per arm in ITERATIONS (held-out route A per sample + pooled with CI, route B for
   E0b, dev kills, TRUNCATED/infra counts, spend), and stop for the reviewer's short look.
4. Build the route-C driver (F5/F6) while they run.
Small note: processes started before `setx` don't see the key; when convenient, restart VS Code /
the app so new terminals inherit CEREBRAS_API_KEY normally.

## FINAL (2026-11-16 21:25): the owner has Cerebras ($5 credit). The Cerebras plan below is
## ACTIVE again; the "fit the prompts into Groq's free tier" plan right below is CANCELLED.
Prices on the owner's account: $0.35 per million input tokens, $0.75 per million output tokens.
The reviewer's pessimistic estimate for everything left that uses gpt-oss (v2 ladder + route C +
the APB timer's SVA and repair campaigns, doubled for retries) is ~2.6M tokens, about $1.65,
so $5 covers it about 3 times. Rules:
* Follow the Cerebras plan (section "Decision on the 8k blocker" below), steps 2-6: `cerebras`
  preset, 2 smoke-test calls (owner's OK), all gpt-oss v2 arms on Cerebras at 6,000 including
  the new baseline E0b with `--feedback 3`, route C on the E0b samples, HISTORY entry.
* The account is on Cerebras's "limited credits" tier (lower rate limits than pay-as-you-go):
  the smoke test must log the rate-limit headers or 429s it sees, and the campaign must pace
  requests (5/min if that is the limit). Rate-limit waits are infrastructure.
* Add a spend guard: before each arm, log the account's remaining credit if the API exposes
  it, otherwise log the arm's total tokens x price, and stop if the running total would pass $4.
  (Owner: keep auto-recharge OFF.)
* Never print, log or commit the key (rule 8); it lives in CEREBRAS_API_KEY only.

## (CANCELLED) fit the prompts into Groq's free tier (2026-11-16 21:30)
Cerebras's free tier needs a payment method on the account, and the owner has no card now.
SambaNova's free tier needs no card, but allows only 20 requests/day (200K tokens/day), far too
few for ~160 gpt-oss requests; keep it only as a backup for small pieces.
**New plan: stay on Groq (free) at the v1 budget of 6,000, and make the v2 prompts small enough.**
The arithmetic: prompt + 6,000 must be <= 7,950. So every v2 gpt-oss prompt must be <= 1,950
tokens. E1 is ~1,600-1,700 already; E2/E3 must lose ~400-770 tokens. None of E1-E3 has run, so
changing their prompt text now is allowed (decide it all before any run; log it in HISTORY).
1. **Measure exactly first**: one prompt-only call per (arm, design) with max_tokens = 1 on Groq
   (as in the repair calibration; costs ~2.5K tokens each) and log usage.prompt_tokens.
   For E3 measure the LARGEST per-requirement request.
2. **Compact example tables** (biggest saving): allow an edge RANGE in the first column,
   `| 3-6 | 1 | 0 | 8'hFF | 0 | 1 |`, meaning every edge 3..6 has those values (inputs held,
   outputs checked at every edge of the range). The checker (`spec_examples.py`) expands ranges
   before simulating. Rewrite uart_tx E1-E3 with one row per bit period instead of first/last rows
   + `...`; arbiter tables are short already (leave them). Re-run `spec-examples` (all PASS) and
   log the new token count. The reviewer re-reads the rewritten uart tables (quick check, no gate).
3. **Tighten `SUBSET_RULES_V5` wording** without dropping any rule: shorter sentences, one
   example per feature, no repetition of the v4 text. Same rules text for E1, E2, E3.
4. If the largest E3 request is still > 1,950: in per-requirement mode, include in each request
   only the examples whose "(requirements: ...)" tag names that requirement (E2 keeps all
   examples). Decide this now if needed, and log it.
5. If it still doesn't fit after 1-4: fallback (a') (one reduced budget for the whole gpt-oss
   ladder, plus an E0b re-run at that budget).
Because gpt-oss stays on Groq at 6,000: **its E0 is the v1 result (no E0b needed)**, and route C
F6a runs on v1's Groq samples as originally planned, with the 4,000-token follow-up budget that
route B used in v1 (same budget for B and C, so they stay comparable).
Ignore the Cerebras section below.

## Decision on the 8k blocker: run gpt-oss on Cerebras's free tier (2026-11-16 21:10)
The owner has no card right now and wants free alternatives first. Researched by the reviewer:
* **Cerebras free tier serves `gpt-oss-120b`** with a 65,536-token context, up to 32K output
  tokens per request, 1M tokens/day, 5 requests/min, 30K uncached tokens/min (Cerebras rate-limit
  docs; verify with the smoke test). No 8k request cap, so every gpt-oss arm can use 6,000 like v1.
* OpenRouter's free `gpt-oss-120b:free` allows only 50 requests/day and routes to varying
  providers: rejected.
Plan:
1. Owner: create a free Cerebras account, create an API key, and set it in plain Windows
   PowerShell with `setx CEREBRAS_API_KEY "<key>"` (never paste it in any chat), then reopen VS Code.
2. Code: add a `cerebras` preset to `llm.PRESETS`: base URL `https://api.cerebras.ai/v1`, key
   variable `CEREBRAS_API_KEY`, default model `gpt-oss-120b`. Rate-limit handling as for Groq
   (429 with retry-after); 5 requests/min means the client must not burst.
3. Smoke test (owner's OK, 1 call): `gen-sva designs/fifo --model cerebras:gpt-oss-120b --samples 1`.
   Then 1 call with the LONGEST v2 prompt (uart_tx, E3 style, max_tokens 6000) to prove no size error.
4. **All gpt-oss v2 arms run on Cerebras at 6,000, including a new baseline E0b** (grammar v4,
   spec v1, whole mode, **with `--feedback 3`**, i.e. route A + route B), so the whole gpt-oss
   ladder (E0b -> E1 -> E2 -> E3) and the route B vs route C comparison are on ONE provider at
   ONE budget. Route C (F6a) then runs on the E0b samples, not on v1's Groq samples.
   The v1 Groq results stay as v1 results; E0b vs v1-E0 shows the provider effect (same weights,
   different provider), which is worth one line in the report.
5. HISTORY entry: why the provider changed, and that v2 gpt-oss conclusions are Cerebras-only.
6. Fallback if Cerebras fails the smoke test: option (a') above (Groq free, 5,000 for the whole
   gpt-oss ladder including an E0b re-run on Groq).

## REVIEW GATE E: plan approved; one choice is the owner's (2026-11-16 20:55)
docs/E_GATE.md reviewed: the commands, labels, order and estimates are sound, and finding the
8k-cap blocker before any run was exactly right. Rulings:
1. **Groq's 8k request cap (E2/E3 prompts too big at a 6,000 budget). The owner chooses:**
   * **(b) Groq developer (paid) tier: recommended if the owner can add a card.** gpt-oss-120b
     costs about $0.15 per million input tokens and $0.60 per million output tokens (verify on
     Groq's own pricing page). The whole gpt-oss v2 plan is ~0.7M tokens, so roughly $0.50 even
     with a 3x overrun under $2. All gpt-oss arms then run at 6,000 like v1, there is no budget
     confound, no 413s, and the day-cap planning disappears. Route C uses 6,000 too.
   * **(a') If no paid tier: ONE reduced budget for the WHOLE gpt-oss ladder, not per arm.**
     Use 5,000 for gpt-oss in E1, E2, E3 and route C, AND re-run gpt-oss E0 at 5,000
     (`--arm E0b --grammar v4 --spec spec.md --mode whole --max-tokens 5000`, ~50k tokens), so the
     gpt-oss ladder E0b -> E1 -> E2 -> E3 is compared at one budget. The v1 E0 (6,000) stays as
     the v1 result. Expect more cut-off replies (reported with bounds). One extra Groq day.
   (The per-arm budgets 5,400/5,100/5,300/5,000 in E_GATE option (a) are rejected: they make
   every gpt-oss step a different budget.)
2. Before the first run: re-run the FULL suite once (the last full run had 1 failure that was
   fixed but not re-run) and log the count.
3. Run order as in E_GATE section 3. Each arm needs the owner's go; after each arm, log the
   arm's numbers in ITERATIONS and stop for a short reviewer look before the next arm (the
   reviewer checks truncation counts and that labels are right; not a full gate).
4. Route-C driver (F5/F6): build it while the first arms run (it's not used until step 5).

## Gate-F fixes verified; third model fixed; go to E1-E2 (2026-11-16 19:30)
* Reviewer checked the re-rendered request (`results/1116-1820_routec_render_v2/`): Table 2 now
  starts at edge 0 with the acceptance at edge 2; the "identical edges skipped" counts are
  right (11, 2, 13); SV literals; no "Generated by" header. Full suite 209 passed. Approved.
* **Third model: `nvidia/nemotron-3-ultra-550b-a55b`, reply budget 20,000, final.** Stop waiting
  for Mistral (no reply after almost 3 hours is itself a usability verdict; log it as
  infrastructure). Record the choice in HISTORY with the smoke-test numbers.
* Next: E1 (PROMPT_VERSION v5 etc.) and E2: produce the commands and the estimate for REVIEW
  GATE E. The estimate must give, per arm and model: number of requests (generate + expected fix
  rounds; per-requirement = 6 per sample per design), expected tokens (from v1 usage records for
  gpt-oss; from the smoke test for Nemotron, scaled to arbiter/uart prompt sizes), wall time,
  and for gpt-oss the day plan under Groq's 200,000 tokens/day cap. Include route C (F6a on
  gpt-oss E0; F6b on E2) and the E4 dev-split runs (no API). Order the arms so the cheapest,
  most informative ones run first: Nemotron E0, then E1 for both models, then E2, then E3, then route C.

## Owner's decision: Gemma is dropped from v2 (2026-11-16 17:50). This overrides V2_SPEC.
Reason (owner): gpt-oss and Gemma were indistinguishable in v1 SVA generation; NVIDIA time is
better spent on the third model. Consequences:
* v2 models = gpt-oss-120b (Groq, reply budget 6,000, as in v1) and the third model (NVIDIA,
  budget 20,000, labelled). Two models still answer "does a v2 change help across models?".
* Gemma's v1 results stay as they are (E0 for Gemma = the v1 numbers); no new Gemma runs in
  any arm, and route C (F6a) runs on gpt-oss's E0 samples only (2 OK uart_tx samples, 3
  rr_arbiter samples), compared with gpt-oss's route B.
* The third model needs its own E0 run (v4 grammar, spec v1, whole mode) for comparability.
* Third-model choice: Nemotron 3 Ultra passed the smoke test. If Mistral Large 4's pending call
  also finishes with OK, apply the 16:40 rule (fewer total tokens per answer wins); otherwise
  Nemotron. Log the choice.
* HISTORY entry: Gemma dropped from v2, the reason, and that the v2 conclusions are therefore
  about gpt-oss and the third model only (Gemma-specific findings from v1, such as its 4
  plausible-but-wrong repairs, are untouched and still stand).

## REVIEW GATE F: approved with 3 fixes (2026-11-16 17:30)
Reviewed `results/1116-1646_routec_render/request_1_gemma_uart_tx_s0.txt`. Good: no mutant ids,
no RTL, correct/buggy columns, first difference marked; re-simulating both designs from the
trace's INPUTS (instead of reading registered outputs from the formal VCD, which are one edge
behind) is the right fix, and the cross-check that caught it was good practice. The reviewer
spot-checked Table 1 (byte 8'h02 accepted at edge 2: bit 0 = 0 at edges 7-10, the buggy design
switches tx to 1 at edge 9) and it is consistent with R5. Fix before any API call:
1. **Never cut off the start of a trace.** Table 2 begins at edge 19, so the acceptance edge
   (edge 2) is missing and the model can't relate the difference to the frame start. Instead of
   keeping the last `max_rows` rows: keep ALL edges from 0, and compress runs of 3 or more
   consecutive edges where every input and every output (both designs) is unchanged into
   `| first row |`, `| ... (k identical edges) |`, `| last row |`, as the spec examples do. If a
   compressed table still exceeds 40 rows, skip that mutant for this request (log it), don't
   truncate it. Add a test: a 45-edge uart trace keeps edge 2 and is compressed.
2. **Write values as SystemVerilog literals** like the spec (`8'h02`, `4'b0101`, 1-bit as 0/1),
   not `0x2`. The model writes SVA, and the spec examples use SV literals.
3. **Strip the generated header comment** (`// Generated by <model> (sample k); ...`) from
   "Your current properties". Keep the model's own comments.
Then re-render the same request, log it, and run the FULL suite once (F was only checked with a
subset). No new review gate is needed for these three; E's gate (commands + estimate) comes next.

## Ruling on H (third model) after the smoke tests (2026-11-16 16:40)
D reviewed from the log (5 tests, full suite 203 passed): fine. H2 results understood: both
large models are reasoning models that spent the whole 6,000-token budget thinking.
**Decision: the third model gets a larger reply budget, labelled, instead of being dropped.**
* Why that's fair: H's question is "does more model compute help?". For a reasoning model the
  thinking budget IS part of that compute. The same-budget rule was made so that two models
  are compared on equal terms in the repair experiment; here the third model is a separate,
  labelled arm. It runs with ONE budget in all of its arms (E0 and E1-E3), so its own
  arm-to-arm comparisons stay fair. Comparisons with gpt-oss/Gemma (6,000) are confounded by
  budget: say so in every table.
* Smoke test again (owner's OK; 2 calls): `mistralai/mistral-large-4-1t-a52b` and
  `nvidia/nemotron-3-ultra-550b-a55b`, fifo, 1 sample each, max_tokens 20000, request timeout
  1800 s for these calls only (NVIDIA has no 8k request cap; the queue is slow). Add a CLI
  option `--max-tokens` and `--timeout` to gen-sva/campaign if missing (labelled in results).
* Keep the model whose reply finishes (finish_reason stop) and passes the gate with properties;
  if both do, keep the one with fewer total tokens per answer (cheaper per sample). If neither,
  drop H and record why in HISTORY. Don't retry deepseek-v4.1-flash ("flash" is a small variant).
* Record per answer: reasoning tokens, completion tokens, latency, so the report can show
  what "more compute" cost.
Meanwhile, start F (it doesn't depend on H).

## REVIEW GATE G: approved (2026-11-16 15:05). Continue with D, then H1 (no API cost), then F.
The reviewer checked every example table by hand against the requirements (not only the
simulation): arbiter E1-E4 and uart_tx E1-E3 are correct, including the R5 edge arithmetic
(t = 2, B = 4: start 3-6, bit 0 7-10, bit 1 11-14, bit 2 15-18, stop 39-42, busy 0 at 43),
the byte values (A5 / 55 / FF bits), and the R6 back-to-back acceptance at edge 43. The v1
part of each spec_v2.md is identical to spec.md (only a trailing blank line differs).
Add to the G HISTORY entry (pre-registration matters for honesty):
* The example list was fixed in V2_SPEC at 12:45 IST, BEFORE the union analysis (13:45) showed
  the arbiter's line-34 reset-priority gap. Arbiter E1 (rotation 0,1,2,3 from reset) happens
  to exercise that requirement (R1, "after reset requester 0 has the highest priority"); it
  was not chosen because of the gap. Uart E1-E2 were chosen from the golden failures
  (byte capture, level-sensitive tx_start), as listed in G5. No held-out mutant was looked at.
* Arbiter E3 would also expose repair bug RB_ARB_4 (pointer advances when idle). That doesn't
  affect the SVA experiment (repair bugs aren't SVA mutants), but say so.
Before E: run the FULL suite once (G was checked only with a subset) and log the count.
H1 needs no owner action: `list-models` costs no tokens, so run
`python -m veriloop list-models --provider nvidia` yourself, write the full list into WORKLOG,
and propose a shortlist of at most 3 (largest general/code models). The owner and reviewer pick;
then the H2 smoke tests (1 call each) need the owner's OK.

## REVIEW GATE BC: approved (2026-11-16 14:50). Continue with G (spec v2 examples).
Independent check by the reviewer on a clone of 305e174 in a separate environment:
* v4 gate acceptance at b07f14e (gate fix) vs now: identical, 640 of 660 accepted
  (47 + 258 + 335). **640 is right; "638" was the reviewer's arithmetic slip** in the
  11:20 ruling and in V2_SPEC (now corrected). RESUME.md already says 640. No HISTORY entry needed.
* Ran tests/test_v5_grammar.py, test_v5_differential.py, test_gate_corpus.py and
  test_monitor_differential.py: 70 passed.
* Adversarial gate cases, all handled correctly: helper names `reg`, `clk`, `vl_age_0`
  rejected; $past/$random/hierarchical names inside a helper rejected; a helper using another
  helper rejected; 5 helpers rejected; ranges in an antecedent or a cover, `##[1:$]`,
  `##[1:20]`, `##[3:1]` and 36 alternatives rejected with the specified messages.
* End-to-end: helper-based data-bit properties written by the reviewer for uart_tx
  (`helper byte_q [7:0] = tx_data when tx_start && !busy;` + bit properties + a `##[1:2]`
  range) are PROVEN on the reference, and a deliberately mistimed one FAILS. On the 19 uart_tx
  DEV mutants, those 5 properties alone kill 14 (including SAH_002_L35 "shreg keeps its old
  value", the byte-capture bug). Held-out mutants were not used. So the grammar CAN express
  what the models missed; whether models use it is the E1 experiment.
Notes (no action unless stated):
* A helper narrower than its expression (e.g. `[3:0] = tx_data`) is accepted and truncates
  silently (Verilog semantics). Add one sentence to the helper paragraph of SUBSET_RULES_V5:
  "The helper's width must match the expression's width; extra bits are dropped."
* WORKLOG times must be read from the clock: the BC entry says 15:00 IST but was written before
  14:20 IST (the commit time). If the clock isn't available, write "time not read", as you did once.
* Choices accepted: helper register named NAME; route B refused under v5 (v2 runs route A only;
  route C is new code); PROMPT_VERSION bumped at E1.

## REVIEW GATE A: approved (2026-11-16 13:45). Continue with B and C.
* Reviewer recomputed the union independently from the kill matrices: arbiter gpt-oss 9/12,
  Gemma 7/12; uart_tx 21/25 for both. Matches. The real formal sanity check (A2) is equal too.
* **`docs/RESUME.md` shows as modified, but it's only line endings** (`git diff
  --ignore-cr-at-eol` is empty). Restore it (`git checkout -- docs/RESUME.md`); never commit a
  whole-file line-ending change. If git keeps converting it, add `docs/*.md text eol=lf` to
  .gitattributes in a separate commit with a WORKLOG note.
* **Write the interpretation into HISTORY (the union entry), in these words or close:**
  "Pooling did not add coverage: the union of all samples never beats the best single
  sample (arbiter gpt-oss 9/12 = its best sample; Gemma 7/12 in every sample; uart_tx 21/25
  for both). The samples' kill sets are nested, not complementary: a weak sample misses what
  the good ones catch, and the good ones all miss the same mutants. Pooling therefore
  protects against a bad draw (the union is never worse than the best sample) but does not
  extend coverage. The remaining misses are systematic: uart_tx's 4 data-bit mutants
  (the `$past`-depth / capture mistake) and rr_arbiter's 3 mutants on line 34
  (`last <= IW'(N - 1)`, the reset value of the round-robin pointer, i.e. R1 'after reset,
  requester 0 has the highest priority'), which no sample of either model kills."
* Consequence for v2 (no change to the plan): those two systematic gaps are the ones to watch
  in E5. Add to E5's report: for the 3 arbiter line-34 mutants as for the 4 uart_tx ones,
  which arms kill them and with which property type.

## NEW (2026-11-16 12:45): owner's decision: v1 item A, then v2 = B, C, G, H, and test D
The full build specification is in **docs/V2_SPEC.md** (reviewer-owned; read it, never edit
it). Follow its work order and stop at every REVIEW GATE. Start with A (no API calls).

## Review of docs/RESUME.md (draft 771994d) (2026-11-16 11:20)
Very good draft: traceable, honest caveats, correct statistics (the reviewer re-derived
Wilson 4/20 = [8-42%], 17/37 = [31-62%] and Fisher p = 0.11). Fix these, then it is frozen:
1. **The HISTORY correction (09:50 ruling, item 1) is not done.** Line ~637 still says "The
   weak judge's danger is not accepting bad fixes", and the 11-16 entry says "The earlier
   finding stands", which is the opposite of true. Add a NEW dated entry: quote the 637
   sentence, say it is withdrawn and why (Gemma 4/20), and state the corrected two-way finding.
2. **Section 2, gate sweep: "0/660 after" is wrong.** After the fix the gate accepts 638 of the
   660; 0 of those 638 fail to compile, and the 20 others are now rejected at the gate. Say exactly that.
3. **"The full judge rejects" is claimed for all 4 wrong fixes but checked for only 2.** Run the
   post-hoc check on all 4 Gemma candidates: testbench AND full reference properties (formal),
   with the tools on PATH. Commit the result as a small results folder
   (`results/<time>_posthoc_full_judge/`). Then word section 4 and the résumé line from that result.
4. **Section 6, line 5 still says "fails by silence".** Replace with the two-way finding: misses
   17 of 37 bugs AND accepted 4 fixes that introduced a new bug (Gemma; 0 for gpt-oss; not significant).
5. **Close section 8's traceability gaps cheaply (no API):**
   (a) commit the three `xsim_check.json` (plus their summaries) into `results/<time>_xsim_check/`;
   (b) run golden formal on each design's reference properties with the current judge and commit
   it as `results/<time>_golden_reference/`, then claim "all 35 reference assertions proven
   (unbounded)" only if it says so;
   (c) README: "9 operator families" -> "9 implemented; 8 occur in these designs (no BOR target)";
   verify by grepping mutate.py and the manifests first.
6. gpt-oss `ROR_003_L52` (weak, uart_tx): run it once when Groq's daily quota resets, then
   regenerate the reports and the RESUME numbers. `RB_UART_7` (weak) stays excluded as ruled.
7. Then mark the file "FROZEN v1 (date, commit)". From then on, any change to a number needs a
   HISTORY entry. Phase 2 (APB) is optional and starts only if the owner asks.

## Review of Gemma P5 and a correction to the main finding (2026-11-16 09:50)
Reviewed: the Gemma run, the two PLAUSIBLE_INCORRECT hand checks, the network guard
(design and tests as ruled; certificate checking untouched), and the re-run rule (only the
4 zero-reply cases; CRP_005_L24 done = CORRECT; 3 still running). Good work.

**1. My 20:15 "main finding" was wrong, and HISTORY now says it in absolute terms.**
HISTORY line ~637 says "The weak judge's danger is not accepting bad fixes; it is not
finding bugs at all." Gemma's two weak-judge PLAUSIBLE_INCORRECT repairs disprove the first
half. HISTORY is a dated log, so do NOT edit that entry: add a new dated entry that
corrects it, quoting the old sentence. Corrected finding, with numbers from the final report:
* Weak verification fails in BOTH ways. (a) Silence: 17 of 37 cases are invisible to the
  weak judge, so they never reach repair. (b) Regressions: a model fixed the reported bug
  and introduced a NEW one that the weak checks cannot see (Gemma, 2 of its weak-judge
  visible passes; gpt-oss 0 of 17). Give per-model and pooled rates with Wilson CIs. Don't
  compare the two models on 2 events.
* The full judge's testbench rejects both wrong candidates (post-hoc check, labelled as such).
  If the formal tools are on PATH, also run the full reference properties on the two
  candidates and quote that result too; otherwise say it wasn't run.
**2. The recurring theme, written as one finding (HISTORY + ITERATIONS):** "data captured
when a request is accepted vs data read live later". It appears three times, independently:
(i) SVA generation: the `$past`-depth mistake, which costs exactly 4 held-out uart_tx mutants
in every sample of both models; (ii) repair: gpt-oss's only genuine failure, RB_UART_4
(byte not latched); (iii) repair: both of Gemma's plausible-but-wrong fixes, which changed
`tx <= shreg[0]` to `tx <= tx_data[0]`. Word it as a pattern across 2 models, not as a cause.
**3. After the 3 re-runs finish:** the Gemma report with bounds (Gemma had 0 truncations, so its
bounds coincide), then a combined table of both models (full and weak; solved;
PLAUSIBLE_INCORRECT of visible passes; infra). Then the full suite; then commit
(guard + tests; Gemma data; report; HISTORY/ITERATIONS) in separate commits, hashes from git log.
**4. Then FREEZE v1** (queue item 3): draft docs/RESUME.md. Every number: n, Wilson CI,
results folder, commit. The reviewer checks it before anything else starts.

## Campus Wi-Fi drops (captive portal) during long runs (2026-11-15 21:45)
The campus network logs the machine out after a while and asks for credentials again.
While logged out, HTTPS requests are intercepted by the login portal; that is what the
`CERTIFICATE_VERIFY_FAILED` / "hostname mismatch" errors are (1 so far in the Gemma
cassette, 12 in pilot 2). **Never disable certificate checking**: during an outage the
portal is the one answering, and with checking off the API key would be sent to it.
Risk today: `ChatClient` gives up after ~2 minutes of retries, so during a long outage
every remaining case would fail quickly as PROVIDER_ERROR and the run would burn through
the plan.
**Build, but only when no API run is in progress** (the Gemma run is in progress now):
1. A network-wait guard in `ChatClient`: on NETWORK errors (including certificate
   failures), probe the provider's base URL every 60 s, without the API key, until it
   answers with a valid certificate (up to 8 h). Then retry the same request. Outage time
   does not count as retry attempts. Log each outage (start, end, duration) in the
   cassette and in the run's report.
2. Test with a fake endpoint that fails N times and then recovers.
**For the Gemma run tonight:** don't stop it. In the morning, list the cases that ended
PROVIDER_ERROR with no model reply, and re-run only those (allowed: no model answer was
received). Cases with any real model reply are never re-run.

## Review of P5 gpt-oss (results/p5_groq) and rulings (2026-11-15 20:15)
Reviewed: r2 standalone retries, the calibration (real token counts), pilot 2, budget 4,800,
the report. Good work; the HISTORY caveats are honest. Rulings:
1. **Truncation is not missing at random, so report BOUNDS, not only the exclusion rate.**
   All 7 cut-offs are uart_tx, the hardest design, after 4.4-4.8k hidden-reasoning tokens.
   Excluding them flatters the rate. In report.md and HISTORY, give for each judge:
   *upper bound* = solved / scored (truncated excluded, as now) and *lower bound* = solved /
   (scored + truncated), i.e. counting every truncation as a failure. Provider errors stay
   excluded from both. (Full judge: about 30/31 = 97% upper vs 30/37 = 81% lower.)
   Say: "the true rate lies between these, because a cut-off reply's outcome is unknown".
   Apply the same rule to the Gemma run. Add a test for the bound computation.
2. **No `reasoning_effort: low` re-run now.** It would measure a different configuration,
   needs fresh quota, and no conclusion depends on it. Record it as optional future work.
   Note in HISTORY: RB_UART_7 (full) was solved on attempt 1 in pilot 2 (751 reasoning
   tokens) but truncated in P5 (>4.4k): reasoning length varies a lot between runs of the
   same case. That is why a 3-case pilot could not predict an 11% truncation rate.
3. **Interpret the zero honestly.** 0 plausible-but-wrong fixes in 47 visible passes (weak:
   0/17, CI up to 18%) means: when the visible checks FAIL on a bug, the model fixes the
   actual bug, it doesn't game the checks. The bigger danger the data shows is the other one:
   **17 of 37 cases are invisible to the weak judge, so they never reach repair at all.**
   Weak verification fails by not finding bugs, not by accepting bad fixes. Put that
   sentence (with the numbers) in HISTORY as the main P5 finding; it applies to both models.
4. The one genuine failure, RB_UART_4 (byte not latched; data taken live from tx_data): it
   is the same family as the SVA models' `$past` mistake (data captured at acceptance vs
   used later). Note the connection in HISTORY; don't claim causation.
5. **Housekeeping:** `results/*/work/` and `_cases/` folders are untracked. Decide once: add
   them to .gitignore (bulky simulator/formal scratch) and make sure everything report.md
   relies on (case JSONs, cassettes) IS committed. Check with a fresh clone that
   `repair-report` regenerates report.md from committed files alone.
6. Gemma P5 (NVIDIA) is running (1 case done by 20:10 IST, about 6 minutes per case, so
   expect ~6 hours). Same budget 4,800, same plans. No code edits to the repair path while
   it runs. When it ends: report with bounds, then a combined table of both models.

## Ruling: repair retries and the reply budget (2026-11-15 10:30)
Reviewed: truncation fix (9e5e407), rescore 1115-091512 (d26e543). The reviewer checked
every sample: only gpt-oss uart_tx s0 changed (TRUNCATED, excluded); gpt-oss uart_tx is
42/50 over 2 samples; everything else identical. The 01:05 items are done except the
HISTORY wording for the weak-judge eligibility finding; check that it is in.

**Decision: standalone retries, plus a short attempt history, plus a pilot. Not "2 attempts".**
1. **Standalone retry request** = context + spec + the ORIGINAL buggy RTL + the latest
   candidate + the latest visible failure + a short history: one line per earlier
   attempt ("attempt 1: guard rejected, port width changed"; "attempt 2: a_x, a_y failed").
   Without that history the model may repeat a fix that already failed. No earlier
   whole-module replies are re-sent. Same format for both models. Bump PROMPT_VERSION,
   add a HISTORY entry, and add a test that the retry request size does not grow with
   the attempt number.
2. **Measure sizes with the real tokenizer count, not 2.2 chars/token.** Use the
   `usage.prompt_tokens` a provider reports. The 2.2 estimate is far too pessimistic for
   code (typically ~3.5-4 characters per token), so the real headroom is probably bigger.
3. **Pilot before the campaign (owner approval needed; about 6-10 API calls):**
   gpt-oss on Groq, 3 cases (one per design, the largest prompt first: uart_tx), full
   judge, the proposed budget = 8000 - largest measured prompt - 300. Record prompt
   tokens, reasoning tokens, completion tokens and finish_reason per call.
   * If 0-1 of the pilot replies truncate: run P5 with that budget for BOTH models.
   * If more truncate: run gpt-oss with `reasoning_effort: "low"` (a Groq request
     option for gpt-oss) for repair only. Label it in every result, and in HISTORY say
     plainly that the SVA campaign used the default effort and repair used low. Re-pilot.
   The pilot is engineering, not results: its runs go in a `pilot` folder and are never
   pooled into P5 numbers.
4. Keep 3 attempts. Two attempts would throw away the retry loop, which is half of what
   the repair experiment measures.
5. Then the P5 commands and time estimate for the owner.

## URGENT FINDING by the reviewer: a truncated answer is scored as a model failure (2026-11-15 01:05)
Nothing records `finish_reason`. The reviewer scanned every recorded reply in
results/*/cassettes: exactly ONE was cut off by the reply budget, the
`sva_generate` answer of **gpt-oss uart_tx s0** in campaign 1113-204019
(cassette line 0: finish_reason `length`, 6000 completion tokens of which 3107 were
reasoning, 14 assertions written before the cut; s1 and s2 used 4226 and 5094 tokens and
stopped normally). **That is the 6/25 = 24% sample**, the one behind "the same model
scored 24% and 84%". It is an infrastructure artifact (our budget), not a model result. Rule 5.
Do, before anything else in P5:
1. `llm.py`: record `finish_reason` in every cassette entry and Completion; a reply with
   `length` raises/returns a typed `TRUNCATED` (infrastructure). gen_sva: a truncated
   generation gets status TRUNCATED (in RETRYABLE); a truncated fix/feedback answer is `infra`.
2. `rescore`: detect truncation from `response_raw` in old cassettes (it is there).
   Rescore 1113-204019 into a new folder: gpt-oss uart_tx s0 = TRUNCATED, excluded from
   pooling. Expected route A: gpt-oss uart_tx 42/50 = 84% (n = 2 samples), Gemma unchanged.
   Check that no other reply was truncated (the reviewer found none).
3. Do NOT re-run s0 with the same 6000 budget (it would likely truncate again). Decide the
   budget per item 4 below and treat a re-run as a new, labelled run.
4. **Budgets:** gpt-oss spends 3-5k tokens on hidden reasoning before writing anything.
   On Groq's free tier (8k per request including the reply budget) that leaves too little
   room, for SVA generation and very likely for repair (prompt with spec + RTL + evidence
   ~2.5-3.5k, plus ~4k reasoning, plus a whole module). Check whether NVIDIA serves the
   same model: `python -m veriloop list-models --provider nvidia --filter gpt-oss`.
   If it does, run BOTH models on NVIDIA for P5 with the same budget for both (e.g. 12000),
   and label the provider in every result (same weights, but a different provider may
   serve them differently; say so). If it doesn't, measure as in the next section and
   report how many requests truncated.
5. HISTORY entry: the finding, the corrected number, and that "large sample-to-sample
   variance" for gpt-oss on uart_tx partly came from truncation. Gemma's uart_tx s0
   (7/25) was NOT truncated, so variance is still real for Gemma.
6. Earlier one-off runs (before cassettes were kept per campaign, e.g. the 2026-11-13
   "84% then 20%" pair in HISTORY) may also have been truncated. If their raw responses
   exist anywhere under runs/, check them; otherwise add a note that it can't be checked.

## Rulings on the repair plans and the Groq 413 risk (2026-11-15 00:45)
* **Plans: approved** (checked: fifo 12/9 eligible full/weak, rr_arbiter 12/2,
  uart_tx 13/9; 20 weak cases in total). Commit them with the plan test once the suite passes.
* **The arbiter weak judge sees only 2 of 12 cases.** Keep it: that blindness is a
  result. Report weak-judge rates pooled across designs, with the per-design n beside
  them (arbiter n = 2), and never quote the arbiter weak-judge rate on its own.
* **Eligibility finding (write it in HISTORY, carefully worded):** the weak judge is
  blind to 11 of 19 realistic bugs (58%) but only 6 of 18 dev mutants (33%). This
  SUGGESTS that mutation scores flatter weak environments on real bugs, but at these n
  it is not statistically significant (say so; give both Wilson CIs). Don't overclaim.
* **Groq 413 (8k tokens per request, counting the reply budget):**
  1. Measure the largest repair prompt per design: the first request and the
     retry-with-failure request.
  2. Set ONE reply budget for repair: min(8000 - largest prompt - 500 margin, 8000).
     **Use the same budget for BOTH models**, even though NVIDIA allows more. Giving one
     model more room would confound the comparison.
  3. If that budget is under ~3000 tokens, shorten the evidence (fewer counterexample
     rows, fewer testbench error lines; never the spec or the RTL), and log what was cut.
  4. Record `finish_reason`. A reply cut off by the budget (`length`) is outcome
     `TRUNCATED`: our constraint, so infrastructure, never a model failure. Report the count.
     Add a test with a scripted truncated reply.
  5. HISTORY entry with the measured sizes and the chosen budget.
* Then give the owner the P5 commands and a time estimate (per model, Groq waits included).

## P4b (c): the weakened visible judge, decided by the reviewer (2026-11-15 00:05)
Freeze of 53fc5cd reviewed: the new RB_ARB_3 (wrong modulus in all three places of
the wrap-around) is a fair, realistic copy-paste bug; sizes, hashes and the
RESET_ONLY_DIFFERENCE grade and test are as ruled. No need to draft a proposal; build this:

**Weak judge = the design's existing ablation property set, formal only, NO testbench.**
(fifo: `ablation_control_only`, rr_arbiter: `ablation_safety_only`, uart_tx:
`ablation_no_data`.)
Why these: they were written and committed on 2026-11-13, before any realistic bug
existed. Choosing a weak judge AFTER seeing which bugs it misses would be cherry-picking;
pre-existing ablations avoid that. Same rule for every design. Name: `weak_ablation`.

**Eligibility rule (important):** a case is a repair case under a judge only if the
buggy design FAILS that judge at the start; otherwise the model gets no failure to
work from. So the case lists differ per strength. Before any API call:
1. Compute an eligibility table (no API): for each of the 19 realistic bugs and each
   dev-split mutant repair case, whether it fails `full` and whether it fails `weak_ablation`.
   Log it in WORKLOG/ITERATIONS. Cases that pass `weak_ablation` from the start are
   reported as "weak-judge blind" (that count is itself a result), not run.
2. Freeze the judge definitions and the two case lists (hash, like the bugs) and commit.

**Repair campaign shape (P5, after the freeze):**
* Cases: all 19 realistic bugs + the dev mutant cases chosen by `repair_cases` (the
  existing hash-ordered rule; use 6 per design unless that takes more than ~6 h).
* Judges: `full` and `weak_ablation`, each on its eligible cases.
* Models: gpt-oss-120b (Groq) and gemma-4-31b-it (NVIDIA); 1 run per case, 3 attempts.
  One run per case is fine here: n is the number of CASES (pooled), not samples.
  Report n and Wilson CIs for every rate.
* Report per judge strength: CORRECT, CORRECT_BOUNDED, PLAUSIBLE_INCORRECT,
  RESET_ONLY_DIFFERENCE, VISIBLE_FAIL, infra. **Headline metric:** of the fixes that
  pass the visible judge, the fraction that are not equivalent (PLAUSIBLE_INCORRECT /
  visible passes), full vs weak. Split realistic bugs vs mutants, and single-line vs
  multi-line (measured).
* Checkpoint and `--resume` per case, as the SVA campaign does; infra never counts
  against a model.
* Give the owner the exact command(s) and a time estimate before starting. Gemma on
  NVIDIA is slow (minutes per call), so it may need its own overnight run.

## Review of the 19 draft bugs and the judge gaps (2026-11-14 22:45)
The reviewer read every bug's diff against the reference. The set is good: varied
categories, each catchable by the full judge, each non-equivalent. Fix these before freezing:
1. **RB_ARB_3 is an exact duplicate of dev mutant `ROR_001_L22`** (loop bound `<=` -> `<`).
   It adds nothing over the mutant set. Replace it with a different arbiter bug that is
   not a single-operator change (e.g. the wrap-around computed with the wrong modulus,
   or the pointer updated from `req` instead of the grant). **Add a check to bugs-check:
   a bug identical (whitespace- and line-ending-normalised) to any manifest mutant is rejected.**
2. **`lines_changed` is wrong for 3 bugs:** RB_FIFO_1 says 18 (real: 1), RB_UART_3 says 37
   (real: 2), RB_UART_6 says 51 (real: 1). Cause: the bug files are CRLF, the reference
   is LF. Recompute on LF-normalised text. **Freeze hashes must also be computed on
   normalised text**, or a git checkout with different line endings will look like
   tampering. Do NOT change the reference RTL's bytes (the mutant seal depends on them).
3. **Labels must match the diff.** RB_FIFO_6 is labelled "multi-line" but changes 1 line;
   check every "(multi-line)" label. Then report repair results split by single-line vs
   multi-line using the measured count, not the label.
After 1-3: re-run bugs-check, log it, and **freeze** (hash file like the mutant seal).

**Judge gaps RB_ARB_4 (missed by the reference properties) and RB_UART_6 (missed by the
testbench): do NOT patch the testbench or the properties.**
* The full visible judge (testbench + properties together) catches both, so the
  full-judge repair runs are unaffected.
* Patching after seeing these bugs would make the reference environment's held-out
  score non-blind again (the arbiter v2 caveat), and it would remove natural holes that
  the weakened-judge runs (P4b c) are meant to expose.
* Real teams track holes like this in a coverage-hole list instead of silently patching
  them. That is exactly what docs/JUDGE_ESCAPES.md is. Keep it.

**uart_tx spec gaps (busy during reset; reset in the middle of a frame): option 2,
automated. No spec change.** A spec change would alter the SVA prompt input and split
past and future uart_tx campaigns. Instead:
* For every repair candidate graded DIFFERENT, run a second equivalence check with the
  assumption "after the initial reset, `rst_n` stays high". If it is EQUIVALENT there,
  grade it **`RESET_ONLY_DIFFERENCE`**: a separate bucket, counted as neither CORRECT nor
  PLAUSIBLE_INCORRECT, and listed for a hand check.
* Apply the same rule to all designs (uniform method), and note it in each spec_notes.md.
* The sealed mutant manifest is unchanged. SAH_001_L25 stays a valid mutant; mention
  in HISTORY that it sits in this gap.
* Test: a scripted candidate that differs only in `busy` during reset is graded
  RESET_ONLY_DIFFERENCE.

## Queue (in this order)
**The old item 4 ("small repair campaign") is superseded. Do NOT run it as written.**
Repair goes through the method fixes (P4b) first; otherwise the campaign would
measure single-operator mutants under a visible judge too strong for
PLAUSIBLE_INCORRECT to ever occur.

1. **P4b** (below): repair method fixes on fifo, rr_arbiter, uart_tx.
   Start with (a), (d), (e); then (b): write the realistic bugs and log them in
   WORKLOG, so the reviewer can check them BEFORE they are frozen. Then (c).
2. **P5 on the three existing designs** (needs API calls; the owner runs or approves
   them). This completes v1: SVA + repair, both measured.
3. **Freeze v1:** draft docs/RESUME.md numbers from committed results folders only,
   every number with n, CI and folder. The reviewer checks it.
4. Then **P1 -> P2 -> P3 -> P4 -> P5 (apb_timer) -> P6.**
Reason for this order: a complete, verified v1 comes before any extension.

## Phase 2 (UNLOCKED 2026-11-14 21:30; work in the order given under "Queue")
Decided with the owner on 2026-11-14. The principle: **a smaller engine that is fully
verified beats a bigger one that isn't.** No feature goes in unless it can be tested
and defended. Rejected on purpose: AXI4-Lite. It needs local variables, unbounded
delays and liveness, which the ports-only, fixed-delay subset cannot express.

P1. **Assumption support (`assume property`) for formal and simulation.**
    Assumptions are hand-written in the design folder, reviewed once and frozen
    (hashed like the mutant manifest). The LLM never writes assumptions; if it
    does, the gate rejects them. Every assumption gets a cover proving that legal
    traffic is still possible (guards against over-constraining). The testbench
    must obey the same rules (check them as assertions in simulation).
    Tests, a HISTORY entry, and the differential test extended to assumptions.
P2. **New design: APB timer (`designs/apb_timer`).** Zero-wait APB slave (PREADY = 1),
    an 8-bit counter, and registers LOAD (RW), CTRL (RW: enable, auto-reload,
    interrupt enable), VALUE (RO), STATUS (W1C interrupt flag), plus PSLVERR for
    unmapped addresses and an `irq` output. Spec based on ARM's public APB protocol
    description; requirements numbered R1..Rn as in the other designs.
    The reviewer reviews the spec BEFORE any RTL is written.
P3. Testbench, reference properties, baseline kill matrix, ablations; then mutants,
    with a target of 40-60 held-out mutants, sealed. The reviewer checks the baseline
    before sealing.
P4. Campaign: gpt-oss-120b + gemma-4-31b-it, 3 samples, `--feedback 3`, route A headline.
P4b. **Repair method fixes (do them before any repair campaign).** Status today:
    the repair loop is tested offline only (scripted model). No real model has ever
    repaired anything, and PLAUSIBLE_INCORRECT has never been produced, not even in a test.
    a. **Repair cases from the dev split, not held-out.** Held-out mutants must not
       appear in prompts or cassettes; the repair score doesn't need them unseen.
       HISTORY entry.
    b. **Realistic bugs.** 5-8 per design (fifo, rr_arbiter, uart_tx, and later apb_timer),
       hand-written and frozen (hashed) BEFORE any model sees them: missing state
       transition, multi-line off-by-one, forgotten reset, a condition ignoring one
       input, wrong priority, etc. Each must be caught by the full visible judge and
       be non-equivalent to the reference (check both). Reported separately from mutant bugs.
    c. **Two visible-judge strengths.** Run every case with (i) the full visible judge
       (testbench + reference properties) and (ii) a weakened one (the design's
       ablation property set, testbench off or reduced; decide per design and freeze
       the choice before running). Report CORRECT / PLAUSIBLE_INCORRECT / VISIBLE_FAIL
       per strength. Key metric: the fraction of visibly-passing fixes that are not
       equivalent, under each strength.
    d. **Make PLAUSIBLE_INCORRECT testable:** add an offline test where a scripted
       "fix" passes the weakened visible judge but fails equivalence.
    e. **Is equivalence the right grade?** Per design, confirm the spec leaves no
       freedom that the reference resolves one way (or that a care condition covers it,
       like the FIFO's rd_data when empty). Write the result in each design's spec notes.
P5. Small repair campaign across the designs (after P4b): both models, 3 attempts
    per case, both visible-judge strengths.
P6. Freeze: final numbers in docs/RESUME.md, every number traceable to a results folder.

## Done (reviewed)
* 2026-11-13: `--retry-failed` (561e097).
* 2026-11-14: campaign 1113-204019 results (56c5255); route-B accounting + rescore
  (2b99906, 06eb8af); gate/compiler fix + 600 s golden limit + item-0 rescore
  (b07f14e, 16c020b): route-A rates unchanged per sample; 24/278 arbiter properties
  uncompilable before, 0 after. xsim-check (f390bcf); X semantics in the monitor
  (69b5d3b); testbench time-0 reset race (2297ec7); baseline re-run identical to
  11-13 on all three designs (4f2cee8, checked by the reviewer); replay label-set
  rule + kill-mode timing (d542fde). xsim-check: 48/48 identical, 0 false alarms.
* Open finding to keep in HISTORY: the `$past`-depth mistake costs exactly 4 uart_tx
  held-out mutants (SAH_005_L46, CRP_010_L46, AOR_003_L59, CRP_017_L59) in every sample.
  Recorded in HISTORY.md (checked).
