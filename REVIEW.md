# Strict quant interviewer review

Reviewed: `main` at `89f09df`, on 2026-12-25. Python 3.13.18, pandas 3.1.2, numpy 2.5.5, pyarrow 27.0.0.
This file only reports. No code or test was changed. Points are ordered by how much they would hurt in an interview.

**NOT RUN:** anything on the real BTC/USDT file. It is not in the repo and Binance was not reachable from the
review machine. So I don't know whether the strategy makes money, or whether the pinned hash matches the real file.
Every price series below is **FAKE** and labelled so.

## 1. The no-lookahead test passes when the backtest looks ahead

`tests/test_no_lookahead.py:9` and `:11`, guarding `src/backtest.py:6`

The test shocks only the last bar, then drops the last bar from the comparison. A position that uses the same bar's
close changes only that last bar's P&L, so the test cannot see it. I removed the `shift(1)` in a scratch clone and
the test still passed:

```console
$ sed -i "s/side.shift(1).fillna(0.0)/side.fillna(0.0)/" src/backtest.py; git diff -U0; python -m pytest -q
-    pos = side.shift(1).fillna(0.0)              # act on NEXT bar -> no lookahead
+    pos = side.fillna(0.0)              # act on NEXT bar -> no lookahead
.                                                                        [100%]
1 passed in 0.26s
```

It does catch a worse leak: with `shift(-1)` it reports `1 failed`. The committed code does have the `shift(1)`;
the problem is that nothing protects it. The missed leak matters: on FAKE zero-drift random walks, where the true edge
is zero, removing the shift lifts the mean annualised Sharpe from -0.0071 to 0.8641 (script in the appendix).

Fix: shock a bar in the middle, and assert that P&L on the shocked bar uses only the position known one bar earlier.

## 2. The meta-labeling pipeline is described in the present tense but does not exist

`README.md:10-13` and `README.md:20-28`, against `src/labeling.py`, `src/features.py`, `src/cv.py`,
`src/meta_model.py` (all empty, so there is no line to cite) and `src/bars.py:1-4`

```console
$ wc -l src/*.py
   0 src/__init__.py
  13 src/backtest.py
   4 src/bars.py
   0 src/cv.py
  67 src/data.py
   0 src/features.py
   0 src/labeling.py
   0 src/meta_model.py
   9 src/primary.py
  93 total
$ python -c "import pandas as pd; from src.bars import time_bars; print('time_bars returns:', time_bars(pd.DataFrame({'close':[1.0]})))"
time_bars returns: None
```

Triple-barrier labels, uniqueness weights, purged CV, dollar bars and the classifier are all missing. Even the time-bar
baseline is a docstring and comments. `README.md:41` ("No logic implemented yet") is the only disclosure, it comes after
the claims, and it is itself out of date because the primary model and backtest exist.

Fix: mark each item in "How it is validated" as planned or done.

## 3. Costs are about ten times too low, and shorting is free

`src/backtest.py:4`, `src/backtest.py:8`, `configs/ma_crossover.yaml:10`, `README.md:35`

The default is 1 bp per unit of turnover. Binance lists 0.100% (10 bp) for a regular user on spot, and 0.023% (2.3 bp)
for a VIP 9 taker, the best tier ([fee schedule](https://www.binance.com/en-NG/fee/schedule), read 2026-12-25).
So 1 bp is below every listed taker rate, before spread or slippage.
`src/data.py:15` pulls the spot pair, yet `src/primary.py:8` goes short and no borrow cost is charged.
`README.md:35` says slippage is an assumption, but the only mention of slippage in the repo is that sentence:

```console
$ grep -rnEi 'slippage|borrow|funding' --include=*.py --include=*.md --include=*.yaml .
README.md:35:- Costs are modelled, not measured. Slippage is an assumption, not an observation.
```

On FAKE random walks the length of the data window, the 20/50 crossover trades 192.69 units of turnover on average.
Moving from 1 bp to 10 bp takes the mean summed return from -0.0014 to -0.1748. Costs would decide the config's
hypothesis ("should make money after costs", `configs/ma_crossover.yaml:3`).

Fix: default to 10 bp plus an explicit slippage term, charge borrow on shorts or go long/flat, and report a cost sweep.

## 4. The Sharpe annualisation is wrong for this data

`src/backtest.py:12`

`periods=252` is for daily equity bars. The config uses 1h bars (`configs/ma_crossover.yaml:9`) on a market that trades
all day, every day, so a year has 8,760 bars. The default understates the magnitude of Sharpe by a factor of
5.896:

```console
$ python -c "print('sqrt(8760/252) =', round((8760/252)**.5, 3))"
sqrt(8760/252) = 5.896
```

The error shrinks the number instead of flattering it, but an interviewer will still ask why 252. The function has no
caller and no test, and the drawdown and configuration count promised at `README.md:27-28` have no code.

Fix: make `periods` a required argument, or derive it from the bar frequency, and test it against a hand-computed value.

## 5. No result can be reproduced, and the data check accepts fake data

`check_data.py:10-21`, `data.sha256:1`, `src/data.py:58-59`, `requirements.txt:1-9`, `configs/ma_crossover.yaml:1-11`,
`README.md:45-48`

I wrote a FAKE file (every price and volume equal to 1.0) to the real cache path. The project's check reports it clean
and exits 0. Only running `sha256sum` by hand catches it, and nothing in the repo or README runs that:

```console
$ python check_data.py; echo "check_data exit=$?"
rows            : 260,640
expected minutes: 260,640
missing minutes : 0 (0.0000%)
duplicate ts    : 0
monotonic       : True
zero-volume     : 0
non-positive px : 0
check_data exit=0
$ sha256sum -c data.sha256
data/BTCUSDT_1m_2026-02-01_2026-08-01.parquet: FAILED
```

(The `window` line of the output is left out.) The hash is also fragile. It covers parquet bytes, which depend on the library version, and
`requirements.txt` pins nothing. The same FAKE three-row frame gives two hashes:

```text
pandas 3.1.2 pyarrow 27.0.0 af97defeb2846ab5
pandas 3.1.2 pyarrow 22.0.0 fa0fe64e1abc155a
```

So a correct fresh download can fail the hash. Beyond the data, no code reads the YAML config, there is no `runs/`
folder or `results.csv`, and the README's reproduce steps stop at `pip install`. The config also sets `cv: none`
(line 11) and judges the hypothesis on the whole window, so any result would be in-sample.

Fix: hash the values rather than the file, check that hash on load and raise on mismatch, pin versions, and add one
command that goes from config to a row in `runs/results.csv`.

## Verdict

The one-bar delay, the frozen data window and the written falsifiable hypothesis are good instincts. I would still not
pass this as a meta-labeling project, because the meta-labeling part has not been written. Fix point 1 first: it is
small, and every later result depends on it.

## Appendix: script behind the FAKE-data numbers

Run from the repo root.

```python
# FAKE DATA: zero-drift Gaussian random walk, 1h bars, Feb-Jul 2026 length. Not BTC prices.
import numpy as np, pandas as pd
from src.primary import ma_crossover
from src.backtest import naive_backtest, sharpe
n = 181*24
R = []
for seed in range(200):
    r = np.random.default_rng(seed).normal(0, 0.005, n)
    c = pd.Series(100*np.exp(np.cumsum(r)))
    s = ma_crossover(c)
    ret = c.pct_change().fillna(0.0)
    turn = s.shift(1).fillna(0.0).diff().abs().fillna(0.0)
    p1, _ = naive_backtest(c, s, 1.0); p10, _ = naive_backtest(c, s, 10.0)
    R.append((turn.sum(), p1.sum(), p10.sum(), sharpe(p1, 8760), sharpe(s*ret - turn/1e4, 8760)))
d = pd.DataFrame(R, columns=["turnover_units", "net@1bp", "net@10bp", "sharpe8760@1bp", "LOOKAHEAD_sharpe8760@1bp"])
print("FAKE random walk, 200 seeds, bars =", n); print(d.mean().round(4).to_string())
```

```text
FAKE random walk, 200 seeds, bars = 4344
turnover_units              192.6900
net@1bp                      -0.0014
net@10bp                     -0.1748
sharpe8760@1bp               -0.0071
LOOKAHEAD_sharpe8760@1bp      0.8641
```
