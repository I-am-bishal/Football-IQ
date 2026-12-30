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


def _cutoffs(d: pd.Series, a: float, b: float) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Cut dates at cumulative row fractions a and b over the unique dates, so a date that holds many rows is never split."""
    counts = d.value_counts().sort_index()
    cum = counts.cumsum() / counts.sum()
    dates = counts.index
    ia = int(np.argmax(cum.to_numpy() >= a - 1e-12))
    ib = int(np.argmax(cum.to_numpy() >= b - 1e-12))
    return dates[ia], dates[ib]


def chronological_split(dates: pd.Series, train_frac: float, val_frac: float) -> Split:
    """Train < validation < test by date. If the final date alone holds more rows than the test share (e.g. a snapshot of
    every player's current value taken on one day), that date becomes the test set and the earlier rows are split in the
    same train:validation proportion. That is also the realistic test: predict today's value from older history."""
    if not 0 < train_frac < 1 or not 0 < val_frac < 1 or train_frac + val_frac >= 1:
        raise ValueError("train_frac and val_frac must be in (0,1) and sum to less than 1")
    d = pd.to_datetime(dates).reset_index(drop=True)
    last = d.max()
    train_end, val_end = _cutoffs(d, train_frac, train_frac + val_frac)
    if val_end >= last:  # the last date is a mass point: it becomes the test set
        earlier = d[d < last]
        if earlier.empty:
            raise ValueError("Not enough distinct valuation dates to form three chronological periods")
        share = train_frac / (train_frac + val_frac)
        train_end, val_end = _cutoffs(earlier, share, 1.0)
        # the validation period ends at the last date before the mass point
        val_end = earlier.max()
        if not train_end < val_end:
            train_end = earlier.drop_duplicates().sort_values().iloc[-2] if earlier.nunique() > 1 else train_end
    if not train_end < val_end < last:
        raise ValueError("Not enough distinct valuation dates to form three chronological periods")
    train = (d <= train_end).to_numpy()
    val = ((d > train_end) & (d <= val_end)).to_numpy()
    test = (d > val_end).to_numpy()
    if not (train.any() and val.any() and test.any()):
        raise ValueError("A split is empty")
    assert not (train & val).any() and not (train & test).any() and not (val & test).any()
    return Split(train, val, test, train_end, val_end)
