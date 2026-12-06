# Refactor 3 of 3: the `ExtensionBridge` constructor (SE423 M3, code smell: one function validating four unrelated options)

**Smell.** `ExtensionBridge`'s constructor held four validation blocks — one per option — before four assignments. Each block did the same job for a different type, so the branches accumulated in one place: ten decision points plus five parameter defaults. It was the only function in the extension above the project's complexity limit of 10 (ESLint `complexity`, 15; static analysis, M2 baseline and `docs/sqa/static-analysis-final.md` group E).

**Change.** Four module-private guards were extracted: `requireNonEmptyString`, `requireFunction`, `requireNumberAbove` and `requireNumberAtLeast`. Each checks one option and returns it ready to store, so the constructor is four assignments that read as a list of what the bridge needs. Error **types and messages are unchanged** — `TypeError` for `baseUrl` and `fetchFn`, `RangeError` for the two numbers, with the same text. The `baseUrl` trim and trailing-slash strip are preserved, the trim now inside the guard.

**Behaviour pinned first — by tests that already existed.** Unlike the other two refactors, no new test was needed: the parametrised table in `extension/tests/extensionBridge.test.js` (lines 82–88) already pinned all four options — a blank `baseUrl`, a non-string `baseUrl`, a non-function `fetchFn`, a timeout of 0, a negative timeout, a non-finite timeout and a retry delay below 0 — because those cases were written during Card 2B (PR #50). The refactor is safe precisely because that table was written first, and **no test was edited**.

## Before (`eslint --rule '{"complexity":["warn",1]}' background/extensionBridge.js`, on `main` at `283ce97`)

```
 33:3  Constructor has a complexity of 15
 69:3  Async method 'syncTurn' has a complexity of 5
 92:3  Private async method #postWithRetry has a complexity of 5
177:1  Function 'errorForStatus' has a complexity of 7
198:1  Function 'assertValidTurn' has a complexity of 9
```

## After (same command, on this branch)

```
 33:3  Constructor has a complexity of 6
178:1  Function 'requireNonEmptyString' has a complexity of 3
186:1  Function 'requireFunction' has a complexity of 2
194:1  Function 'requireNumberAbove' has a complexity of 4
202:1  Function 'requireNumberAtLeast' has a complexity of 4
```

The constructor goes from **15 to 6**. The remaining 6 is the five parameter defaults plus the function itself; the validation branches are now zero. The four guards are 3, 2, 4 and 4. Every other function in the file is unchanged.

## Whole extension after the change

`eslint --rule '{"complexity":["warn",10]}' background content shared sidepanel` prints nothing: **no function in the extension exceeds 10**. Before the change there was one.

The highest remaining are `assertValidTurn` at 9 — a single flat boolean chain, deliberately readable as one list of what a valid turn is — and `errorForStatus` at 7.

## Other results

- Test suite: **32 files, 319 passed**, before and after, with no test edited.
- `npm run lint`: clean.
- **Mutation check.** Four deliberate bugs were introduced in the extracted guards, one at a time, and each was caught:

  | Mutant | Result |
  |---|---|
  | `requireNonEmptyString` stops rejecting the empty string | 1 failed, 318 passed |
  | `requireFunction` stops rejecting a non-function | 1 failed, 318 passed |
  | `requireNumberAbove` accepts a timeout of exactly 0 | 1 failed, 318 passed |
  | `requireNumberAtLeast` accepts a negative retry delay | 1 failed, 318 passed |

  Each guard is covered by exactly one test, which is what the parametrised table was written to do. This check was run in a scratch copy and is not part of the test suite.

## Together with the other two refactors

| Function | Owner | Tool | Before | After |
|---|---|---|---|---|
| `settings.load_env_file` | Nazaar | Radon | C (11) | A (5) |
| `ExtensionBridge` constructor | Nawal | ESLint `complexity` | 15 | 6 |
| `SidePanelController.handleUserSubmit` | Ammar | ESLint `complexity` | see that write-up | — |

At M2 the project had one function above the complexity limit on each side of the stack. After these refactors it has **none on either side** — 0 Radon blocks above V(G) 10 in the backend, 0 ESLint functions above 10 in the extension.

## Commits

```
refactor(bridge): extract the constructor option guards (complexity 15 -> 6)
```

One commit, no red/green pair: the behaviour is unchanged, which is what a refactor means, and the tests that prove it were already there.
