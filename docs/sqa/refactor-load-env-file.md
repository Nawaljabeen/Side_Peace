# Refactor 2 of 3: `load_env_file` (SE423 M3, code smell: one long function doing three jobs)

**Smell.** `settings.load_env_file` read the file, parsed each line and stripped quotes inside one loop with five conditions. It was the only block in the backend above the project's complexity limit of 10 (radon C, V(G) 11; static analysis, M2).

**Change.** Two small pure helpers were extracted: `_parse_env_line` (one line to a name and value, or `None`) and `_strip_quotes`. `load_env_file` keeps the file reading and the `OSError` to `ConfigError` translation and loops over the helpers. Behaviour is unchanged.

**Behaviour pinned first.** `backend/tests/test_env_file_parsing.py` (21 cases: quotes, `=` inside a value, comments, blank and malformed lines, empty names, duplicate keys) was committed before the refactor (`08b2195`) and passed on the old code. It passes unchanged on the new code, and no existing test was edited.

## Before (`python -m radon cc settings.py -s`, on `main` at `ab88416`)

```
settings.py
    F 29:0 load_env_file - C (11)
    F 62:0 load_settings - B (7)
    F 52:0 _positive_int - A (5)
    C 21:0 Settings - A (1)
```

## After (same command, on this branch at `1a778c5`)

```
settings.py
    F 72:0 load_settings - B (7)
    F 36:0 _parse_env_line - A (5)
    F 46:0 load_env_file - A (5)
    F 62:0 _positive_int - A (5)
    F 29:0 _strip_quotes - A (4)
    C 21:0 Settings - A (1)
```

`load_env_file` goes from C (11) to A (5). The two helpers are A (5) and A (4).

## Whole backend after the change

`python -m radon cc . -s -nC --exclude "tests/*,.venv/*"` (blocks at C or worse) printed nothing: there are none. Before the change there was one, `load_env_file`.

`python -m radon cc . -s -a --exclude "tests/*,.venv/*"`: 81 blocks analysed, average complexity A (2.42).

## Other results

- Test suite after the refactor: 353 passed (332 existing tests plus the 21 pinned cases).
- Pylint on `settings.py` after the change: 9.14/10. The remaining messages are three long lines, a missing final newline and a missing class docstring. None of them are in the refactored code, and they belong to the static-analysis triage.
- Ruff on `settings.py`: all checks passed.
- Three deliberate bugs in the parser (quote stripping removed, quote match check removed, the "no `=`" skip removed) were each caught by the pinned tests. This check was run once in a scratch copy and is not part of the test suite.

## Commits

```
1a778c5 refactor(backend): extract env line parsing and quote stripping from load_env_file
08b2195 test(backend): verify - pin load_env_file parsing before the refactor
```

## White-box view

The CFGs of the function before (V(G) 11) and after (V(G) 5), with one basis-path test per path of the new version, are in `whitebox-load-env-file.md`.
