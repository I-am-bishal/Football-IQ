"""Chronological train / validation / test split by valuation date. Never random: random splits let the model see the future."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Split:
    train: np.ndarray  # boolean masks aligned with the input frame
    val: np.ndarray
    test: np.ndarray
    train_end: pd.Timestamp
    val_end: pd.Timestamp


def chronological_split(dates: pd.Series, train_frac: float, val_frac: float) -> Split:
    if not 0 < train_frac < 1 or not 0 < val_frac < 1 or train_frac + val_frac >= 1:
        raise ValueError("train_frac and val_frac must be in (0,1) and sum to less than 1")
    d = pd.to_datetime(dates).reset_index(drop=True)
    train_end = d.quantile(train_frac, interpolation="lower")
    val_end = d.quantile(train_frac + val_frac, interpolation="lower")
    if not train_end < val_end:
        raise ValueError("Not enough distinct valuation dates to form three chronological periods")
    train = (d <= train_end).to_numpy()
    val = ((d > train_end) & (d <= val_end)).to_numpy()
    test = (d > val_end).to_numpy()
    if not (train.any() and val.any() and test.any()):
        raise ValueError("A split is empty")
    assert not (train & val).any() and not (train & test).any() and not (val & test).any()
    return Split(train, val, test, train_end, val_end)
