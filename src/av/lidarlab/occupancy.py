"""Bonus D (optional): a bird's-eye-view occupancy grid with free / occupied / unknown cells.

Written for the lab. ``occupied``: cells with object points (above ground by ``h_min``); ``free``: cells that
contain ground points only (the ray reached the ground, so nothing stands there); ``unknown``: cells with no
points (shadowed behind an object, out of range, or dropped out). This is a one-frame, ray-free
approximation, not a probabilistic occupancy map.
"""
from __future__ import annotations

import numpy as np

UNKNOWN, FREE, OCCUPIED = 0, 1, 2
__all__ = ["occupancy_grid", "UNKNOWN", "FREE", "OCCUPIED"]


def occupancy_grid(xyz, ground, cell=0.5, extent=50.0, h_min=0.25):
    """Grid of shape (n, n), n = 2*extent/cell, indexed [ix, iy] from (-extent, -extent). ``ground`` = {"normal", "d"}."""
    p = np.asarray(xyz, float)[:, :3]
    n = int(round(2 * extent / cell))
    nrm = np.asarray(ground["normal"], float)
    h = p @ nrm + float(ground["d"])  # signed height above the plane
    ix = np.floor((p[:, 0] + extent) / cell).astype(int)
    iy = np.floor((p[:, 1] + extent) / cell).astype(int)
    ok = (ix >= 0) & (ix < n) & (iy >= 0) & (iy < n)
    grid = np.full((n, n), UNKNOWN, np.uint8)
    g = ok & (h < h_min)
    grid[ix[g], iy[g]] = FREE
    o = ok & (h >= h_min)
    grid[ix[o], iy[o]] = OCCUPIED  # occupied wins over free
    return grid
