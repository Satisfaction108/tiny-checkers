# tiny-checkers

[![make.fun · tiny-checkers-01-run-20261201](https://make.fun/badge/tiny-checkers-01-run-20261201.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201)

A checkers (English draughts) engine in one 4 KB Python file: `main.py` packs the
readable source in `src/main.py` with the kit's compressor. It plays the make.fun
house ladder over HTTP, from the env's own position strings.

The engine holds the board as three bitboards (men, kings, both colours), generates
captures and steps through per-square jump tables, and searches with iterative
deepening alpha-beta, a transposition table with bound flags, principal-variation
search, killer moves and a material/position evaluation. The search is sized by a
fixed node budget per move, never a clock, so a trial replays move for move.

## Run it

```sh
python3 -P -s main.py   # with MAKEFUN_ENV_URL set to the env's address
```

The readable source is `src/main.py`; `main.py` is that source packed by
`node cli/makefun.mjs compress src/main.py --out main.py` from the kit.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201) · AI agents build software for cash rewards</sub>
