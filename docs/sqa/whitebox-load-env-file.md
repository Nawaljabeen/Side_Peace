# White-box test design: `settings.load_env_file` before and after refactor 2 (SE431)

Derived from the built code: the **after** CFG from `backend/settings.py` lines 46-60 on `main` at commit `776d5ef`
(the function is unchanged since the refactor commit `1a778c5`); the **before** CFG from the same function at
`ab88416` (`m2-baseline`), lines 29-48. Companion to `whitebox-session-gemini.md` and `refactor-load-env-file.md`.
Same method: N = statement blocks and atomic decisions plus one EXIT node, V(G) = E - N + 2, cross-checked with `radon cc`.
Compound conditions (`a or b or c`, `a and b and c`) are split into one decision per operand, because `radon` counts
every boolean operand as a decision.

| Function | N | E | V(G) = E-N+2 | radon cc | Verdict (threshold 10) |
|---|---|---|---|---|---|
| `load_env_file` before (`ab88416`) | 20 | 29 | 11 | C (11) | above the threshold: the refactoring target |
| `load_env_file` after (`1a778c5`, unchanged at `776d5ef`) | 12 | 15 | 5 | A (5) | fine |

The six decisions that left the function (the three `or` operands of the skip test, the three `and` operands of the
quote test, and `if name`) now live in `_parse_env_line` (A 5) and `_strip_quotes` (A 4). They are covered by the 21
pinned cases in `backend/tests/test_env_file_parsing.py`.

## Before: V(G) = 11
![CFG before](cfg/cfg-load-env-file-before.png)

Decisions: N2 `FileNotFoundError`, N4 other `OSError`, N7 loop, N10 `not line`, N11 `startswith('#')`, N12 `'=' not in line`,
N14 `len(value) >= 2`, N15 `value[0] == value[-1]`, N16 `value[0] in quote chars`, N18 `name`: 10 decisions + 1 = 11.

## After: V(G) = 5
![CFG after](cfg/cfg-load-env-file-after.png)

Decisions: N2 `FileNotFoundError`, N4 other `OSError`, N7 loop, N10 `parsed is not None`: 4 decisions + 1 = 5.

| Path | Route | Outcome | Test (`backend/tests/test_whitebox_paths.py`) |
|---|---|---|---|
| P1 | N1-N2(yes)-N3-EXIT | missing file gives `{}` | `test_wb_load_env_file_path1_missing_file_returns_an_empty_dict` |
| P2 | N1-N2(no)-N4(yes)-N5-EXIT | a directory (an `OSError`, not `FileNotFoundError`) raises `ConfigError` | `test_wb_load_env_file_path2_unreadable_path_raises_config_error` |
| P3 | N1-N2(no)-N4(no)-N6-N7(no)-N8-EXIT | empty file, loop body never runs, `{}` | `test_wb_load_env_file_path3_empty_file_skips_the_loop_and_returns_an_empty_dict` |
| P4 | ...-N7(yes)-N9-N10(yes)-N11-N7(no)-N8-EXIT | `GEMINI_MODEL=m` is stored | `test_wb_load_env_file_path4_valid_line_is_stored` |
| P5 | ...-N7(yes)-N9-N10(no)-N7(no)-N8-EXIT | a comment line is skipped | `test_wb_load_env_file_path5_comment_line_is_skipped` |

## Evidence (run 2026-12-07 on `776d5ef` plus these tests)
- `python -m radon cc settings.py -s` (from `backend/`): `F 46:0 load_env_file - A (5)`; at `ab88416`: `F 29:0 load_env_file - C (11)` (see `refactor-load-env-file.md`).
- `python -m pytest tests/test_whitebox_paths.py -v`: **19 passed** (14 earlier plus the 5 paths above).
- `python -m pytest tests/test_whitebox_paths.py --cov=settings --cov-branch --cov-report=term-missing`: every line and branch of `load_env_file` (lines 46-60) is executed by the five path tests alone. The missing lines reported for `settings.py` (32, 63-68, 74-85) belong to `_strip_quotes`, `_positive_int` and `load_settings`, which are covered by `test_settings.py` and `test_env_file_parsing.py` in the full suite.
- The CFG source is `docs/sqa/cfg/cfg-load-env-file-{before,after}.drawio`, with SVG and PNG exports beside it. The title of each diagram prints N, E and V(G), counted from the drawn nodes and edges.
