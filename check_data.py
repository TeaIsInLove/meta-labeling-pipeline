"""Check that the frozen BTC/USDT file is safe to use.

Compares minutes in my file against every minutes from Feb 1 to Aug 1.
Passes when nothing is missing or duplicated.
Does not stop if the data is bad so I have to read the numbers myself.
"""
import pandas as pd
from src.data import cached_ohlcv, SINCE, UNTIL

df = cached_ohlcv()
expected = pd.date_range(SINCE, UNTIL, freq="1min", inclusive="left")
missing = expected.difference(df.index)

print("window          :", SINCE, "→", UNTIL)
print("rows            :", f"{len(df):,}")
print("expected minutes:", f"{len(expected):,}")
print("missing minutes :", f"{len(missing):,} ({len(missing)/len(expected):.4%})")
print("duplicate ts    :", df.index.duplicated().sum())
print("monotonic       :", df.index.is_monotonic_increasing)
print("zero-volume     :", (df.volume == 0).sum())
print("non-positive px :", (df[['open','high','low','close']] <= 0).sum().sum())
