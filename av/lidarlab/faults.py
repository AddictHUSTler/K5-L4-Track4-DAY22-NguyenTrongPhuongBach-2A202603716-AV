"""Simple LiDAR faults for the robustness step (NumPy, explicit seed). Written for the Day 22 lab."""
from __future__ import annotations

import numpy as np

__all__ = ["add_noise", "dropout", "sector_dropout", "apply_fault"]


def add_noise(xyz, sigma: float, seed: int = 0):
    """Add isotropic Gaussian noise (metres) to every coordinate."""
    p = np.asarray(xyz, np.float32)
    rng = np.random.default_rng(seed)
    return (p + rng.normal(0.0, sigma, p.shape)).astype(np.float32)


def dropout(xyz, rate: float, seed: int = 0):
    """Drop each point independently with probability ``rate``."""
    p = np.asarray(xyz, np.float32)
    rng = np.random.default_rng(seed)
    return p[rng.random(len(p)) >= rate]


def sector_dropout(xyz, width_deg: float, seed: int = 0):
    """Remove all points in one random azimuth sector (a blocked or dirty part of the sensor)."""
    p = np.asarray(xyz, np.float32)
    rng = np.random.default_rng(seed)
    start = rng.uniform(-np.pi, np.pi)
    az = np.arctan2(p[:, 1], p[:, 0])
    rel = (az - start) % (2 * np.pi)
    return p[rel > np.deg2rad(width_deg)]


def apply_fault(xyz, kind: str, level: float, seed: int = 0):
    """``kind`` in {"none", "noise", "dropout", "sector"}; ``level`` = sigma (m), rate, or sector width (deg)."""
    if kind == "none" or level == 0:
        return np.asarray(xyz, np.float32)
    if kind == "noise":
        return add_noise(xyz, level, seed)
    if kind == "dropout":
        return dropout(xyz, level, seed)
    if kind == "sector":
        return sector_dropout(xyz, level, seed)
    raise ValueError(f"unknown fault {kind!r}")
