import numpy as np
import pandas as pd

def naive_backtest(close: pd.Series, side: pd.Series, cost_bps: float = 1.0):
    ret = close.pct_change().fillna(0.0)
    pos = side.shift(1).fillna(0.0)              # act on NEXT bar -> no lookahead
    turnover = pos.diff().abs().fillna(pos.abs())
    pnl = pos * ret - turnover * cost_bps / 1e4  # costs charged on every position change
    equity = (1 + pnl).cumprod()
    return pnl.rename("pnl"), equity.rename("equity")

def sharpe(pnl: pd.Series, periods: int = 252) -> float:
    return float(np.sqrt(periods) * pnl.mean() / pnl.std())
