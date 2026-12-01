import numpy as np
import pandas as pd

def ma_crossover(close: pd.Series, fast: int = 20, slow: int = 50) -> pd.Series:
    """Deliberately dumb primary model: +1 long, -1 short, 0 before warm-up."""
    f = close.rolling(fast).mean()
    s = close.rolling(slow).mean()
    side = np.sign(f - s)
    return side.where(s.notna(), 0.0).rename("side")
