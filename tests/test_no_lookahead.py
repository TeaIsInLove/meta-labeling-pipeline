import numpy as np
import pandas as pd
from src.primary import ma_crossover
from src.backtest import naive_backtest

def test_future_price_does_not_change_past_equity():
    close = pd.Series(100 + np.cumsum(np.random.default_rng(0).normal(size=300)))
    _, eq1 = naive_backtest(close, ma_crossover(close))
    shocked = close.copy(); shocked.iloc[-1] *= 10
    _, eq2 = naive_backtest(shocked, ma_crossover(shocked))
    assert eq1.iloc[:-1].equals(eq2.iloc[:-1])
