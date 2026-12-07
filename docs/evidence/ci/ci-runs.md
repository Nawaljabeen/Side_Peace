# CI evidence register

Collected from GitHub Actions on 2026-12-06. Durations are `updated_at - created_at`; URLs are the authoritative run records. The coverage-upload workflow change in this branch must run after its PR is opened; it is not retroactively present in the runs below.

| ID | Branch / commit | Trigger | Conclusion | Duration | Evidence |
|---|---|---|---|---:|---|
| CI-01 | `feature/content-relay` / `50c9cb9` | pull request | **failure** | 20 s | [run 45008266443](https://github.com/Nawaljabeen/Side_Peace/actions/runs/45008266443) |
| CI-02 | `feature/content-relay` / `165d7eec` | pull request | success | 32 s | [run 45009976775](https://github.com/Nawaljabeen/Side_Peace/actions/runs/45009976775) |
| CI-03 | `refactor/load-env-file` / `7658468` | pull request | success | 22 s | [run 47534807582](https://github.com/Nawaljabeen/Side_Peace/actions/runs/47534807582) |
| CI-04 | `main` / `4235764` | push (merge PR #59) | success | 28 s | [run 47550176209](https://github.com/Nawaljabeen/Side_Peace/actions/runs/47550176209) |
| CI-05 | `fix/fagan-group-c` / `459cfc7` | pull request | success | 30 s | [run 47559656781](https://github.com/Nawaljabeen/Side_Peace/actions/runs/47559656781) |
| CI-06 | `main` / `5bdc906` | push (merge PR #62) | success | 21 s | [run 47560447006](https://github.com/Nawaljabeen/Side_Peace/actions/runs/47560447006) |
| CI-07 | `feature/panel-controller-refactor` / `cb16659` | pull request #66 | success | 21 s | [run 47562816619](https://github.com/Nawaljabeen/Side_Peace/actions/runs/47562816619) |
| CI-08 | `feature/panel-controller-refactor` / `855606a` | pull request #66 | **failure** | 24 s | [run 47563103948](https://github.com/Nawaljabeen/Side_Peace/actions/runs/47563103948) |
| CI-09 | `feature/panel-controller-refactor` / `1beb8cc` | pull request #66 | success | 20 s | [run 47563284350](https://github.com/Nawaljabeen/Side_Peace/actions/runs/47563284350) |
| CI-10 | `main` / `652f034` (**freeze code commit**) | push (merge PR #79) | success | 29 s | [run 47867556295](https://github.com/Nawaljabeen/Side_Peace/actions/runs/47867556295) |

CI-01 to CI-02 is the genuine red-to-green story: the content-relay PR failed at `50c9cb9`, then passed after the test timing correction at `165d7eec`. CI-08 to CI-09 supplies a second, current red-to-green pair: CI caught the jsdom wall-clock threshold flake (median 50.6857 ms against 50 ms); `1beb8cc` distinguishes the real-Chrome 50 ms acceptance target from the jsdom regression threshold and the next run passed both jobs. Capture browser screenshots of the linked GitHub pages into this directory as `ci-01-*.png` through `ci-09-*.png` only if the page visibly shows the corresponding run, SHA and conclusion.

## Freeze run

CI-10 is the run on the freeze code commit: backend 377 passed (99%), extension 322 passed (99.49% statements, 98.29% branches), both jobs green. Its `backend-coverage` (artifact `16082405507`) and `extension-coverage` (artifact `16081516671`) artifacts hold the reports. Details: `docs/sqa/m3-freeze-results.md`.

## Earlier note on the coverage upload

CI-07 proves the new upload steps execute successfully: GitHub retained a non-expired `backend-coverage` artifact (89,861 bytes, artifact ID `15950777366`) and `extension-coverage` artifact (103,986 bytes, artifact ID `15951166600`).

After merge, append the run for the freeze tag/commit and verify both jobs succeeded. Download the `backend-coverage` and `extension-coverage` artifacts from that run; those artifact names come from the CI change in `c11e96b` and will not exist on older runs.
