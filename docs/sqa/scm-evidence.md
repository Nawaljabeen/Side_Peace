# Software Configuration Management: practice and evidence (SE431 M3)

Documented SCM practices for SidePeace, with evidence taken from the repository itself rather than from
intent. Every figure below was measured on `main` and the command that produces it is given, so a reader
can reproduce it.

Repository: `Nawaljabeen/Side_Peace`. The existing baseline is **`m2-baseline`** at `ab88416`.
**`m3-baseline` marks the M3 freeze (code commit `652f034`, tagged 2026-12-07; numbers in `m3-freeze-results.md`)**. Earlier wording: it was planned but did not exist yet; no pre-freeze value in this document
should be presented as a frozen submission measurement.

---

## 1. Branching strategy

**GitHub Flow.** `main` is always releasable. All work happens on a short-lived branch taken from `main`
and returns through a pull request. There is no develop branch and no release branch: for a 3-person,
8-week project, a second long-lived branch would add merge work without adding safety.

Branch names are `type/topic`, matching the commit-message types. Measured across the 44 branches merged
into `main`:

| Prefix | Branches | Used for |
|---|---|---|
| `feature/` | 19 | New modules and cards |
| `fix/` | 10 | Defect corrections, including the Fagan groups |
| `docs/` | 9 | Documentation and SQA artefacts |
| `chore/` | 3 | Tooling and configuration |
| `refactor/` | 2 | Behaviour-preserving restructuring |
| `ci/` | 1 | Pipeline changes |

```bash
git log --merges --format="%s" main | grep -o "from Nawaljabeen/[a-z0-9/_-]*" | sort -u | wc -l
```

## 2. Quality gates

Four gates, all configured in the repository rather than agreed verbally:

| Gate | Configuration | Evidence |
|---|---|---|
| No direct pushes to `main` | Branch protection | `docs/evidence/scm/scm-03-branchprotection.PNG` |
| Peer review before merge | One approval required, author cannot approve their own | `docs/evidence/scm/scm-03-branchprotection.PNG` |
| CI must pass | Both jobs — `backend (pytest)` and `extension (vitest + eslint)` — required | `docs/evidence/scm/scm-04-required-checks.png`, `scm-05-ci-green.png` |
| Merge commits only | **Squash merging and rebase merging disabled** | `docs/evidence/scm/scm-01-merge-settings.png` |

The fourth gate is the one that protects the coursework. Squash-merging a feature branch would collapse its
red-green-refactor commits into a single commit and destroy the TDD evidence the SE423 rubric asks for.
This was identified at Milestone 1 as risk **R-03** and closed by disabling the option in repository
settings rather than by asking people to remember.

## 3. Evidence that the gates held

**Only two commits in the project's history were ever made directly to `main`:**

```bash
git log --first-parent --no-merges --oneline main
#   e86a310  intial folder structure setup
#   23d121e  Initial commit
```

Both are repository initialisation, before branch protection was configured. **Every other commit on
`main` — 233 of 235 — arrived through a reviewed pull request.**

| Measure | Value | Command |
|---|---|---|
| Pull requests merged | **44** | `git log --merges --format="%s" main \| grep -c "Merge pull request"` |
| Merge commits on `main` | 79 | `git log --merges --oneline main \| wc -l` |
| Non-merge commits | 235 | `git log --no-merges --oneline main \| wc -l` |
| Commits made directly to `main` | **2** (both initialisation) | as above |
| Messages following `type(scope): summary` | **227 of 235 (96.6%)** | `grep -cE "^(feat\|fix\|test\|refactor\|docs\|chore\|ci)(\(...\))?: "` |
| Commits labelled `red -` | 79 | `git log --no-merges --format="%s" main \| grep -c "red -"` |
| Commits labelled `green -` | 80 | `git log --no-merges --format="%s" main \| grep -c "green -"` |

**On the eight messages that do not follow the convention.** Seven are from Wave 0, the first days of the
project, before the convention was enforced; one is `eb6f13e` from PR #27, where the type and separator
were mistyped (`feat dom :green -...`). Merged history has **not** been rewritten to hide them: rewriting
`main` to make a metric look better would destroy exactly the traceability this document exists to
demonstrate. The convention has been followed without exception since Wave 1, and the reviewer checklist
now includes a line for it.

**On the red/green counts.** Near-exact pairing is the expected shape, not a perfect one: some steps are
verification-only — a test added to prove an existing behaviour, where there is no failing state to commit
first — and those produce a green with no red by design. Each such case is recorded in the team's
knowledge base with the reason.

## 4. Individual contribution traceability

```bash
git shortlog -sne --no-merges main
```

| Contributor | Non-merge commits |
|---|---|
| Muhammad Ammar Zahid | 92 |
| Nazaar Khalid | 77 |
| Nawal Jabeen | 66 |

**One known defect in this measurement:** Nawal's commits appear under two author identities — 65 as
`Nawaljabeen <jabeennawal@gmail.com>` and 1 as `Nawal Jabeen <...@users.noreply.github.com>`, the latter
made through the GitHub web interface. A `.mailmap` file at the repository root resolves both to one
contributor for every `git shortlog` and `git blame` reader:

```
Nawal Jabeen <jabeennawal@gmail.com> Nawaljabeen <jabeennawal@gmail.com>
Nawal Jabeen <jabeennawal@gmail.com> <151862778+Nawaljabeen@users.noreply.github.com>
```

Commit count is not by itself evidence of contribution, and the course guidelines say so explicitly. It is
reported here because it is one input among several — the others being which modules each person's commits
touch, the pull requests they reviewed, and the quality deliverables they led.

## 5. Baseline management

| Baseline | Tag | Commit | Contents |
|---|---|---|---|
| Milestone 2 | `m2-baseline` | `ab88416` | The system as submitted at M2: the frozen state every M2 figure refers to |
| Milestone 3 | `m3-baseline` | **not created yet** | Create only after freeze CI is green, then rerun every M3 measurement on that tag |

A baseline is created only after CI is green on the commit being tagged, and a GitHub release is created
from the tag so the submitted state can be downloaded without a git client. Analysis tools are re-run on
the tag and their raw output stored in `docs/sqa/static-analysis/`, so the figures in the reports and the
code they describe are the same version.

The Fagan inspection used the same discipline at a smaller scale: the inspected code was frozen at
`e0192a5` before the meeting, so every inspector read identical material.

## 6. Defect and change traceability

Three chains connect a problem to the change that fixed it:

- **Requirements → commits.** Commit messages carry requirement IDs (`REQ-F01`, `REQ-Q02`, `REQ-Q05`), so
  `git log --grep=REQ-Q05` returns the work done for a requirement.
- **Inspection defects → pull requests.** The Fagan defect IDs were fixed in grouped pull requests
  (#56, #57, #62, #63, #64), each PR naming the defects it closes.
- **CAPA items → fix commits.** Each corrective action records the red and green commit that closed it —
  for example CAPA-01, the concurrent-read defect, red `c7e47fe` and green `2fdaf4c`.

Issues were used one per task, with pull requests closing them by number.

## 7. Process incidents and corrective actions

Recorded because an SCM section that reports no incidents is not credible. Each was caught, each produced a
preventive action, and none reached `main`.

| Incident | How it was caught | Preventive action |
|---|---|---|
| A CI commit was made on local `main` instead of a branch | The push was rejected by branch protection | Run `git branch` before committing; the gate caught it, which is the gate working |
| `pytest --cov` run from the repository root instead of `backend/`, producing 15 false failures | Investigated rather than accepted | Documented in the README; always `cd backend` first |
| A branch created from a stale `main` because `&&` is not supported in PowerShell 5.1, so `git pull` never ran | `npm ci` failed | One command per line; check `git log --oneline -1` after a pull |
| A red commit mislabelled as green on an unmerged branch | Reading `git log --oneline` before opening the PR | Fixed on the feature branch before it was pushed for review; read the message before every commit |
| Two members started the same card in parallel | Noticed before any conflicting commit | Check remote branches and open PRs before starting; announce the card in the team log |
| Static-analysis findings that described the environment rather than the code | Diagnosed when counts differed between machines | Tool limits moved into `backend/pyproject.toml`; interpreter and tool versions recorded with the results |

The pattern worth noting: in every case the problem was found by a gate, a tool, or a check performed
before pushing — not after a merge.

## 8. Limitations

- Branch protection was configured after the first two commits, so those two are not covered by it.
- Merged history is not rewritten, so the eight early non-conforming messages remain visible.
- The `.mailmap` in §4 is a recommendation at the time of writing; until it is committed, `git shortlog`
  splits one contributor across two identities.
