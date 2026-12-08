"""Lab data: synthetic ONCE-style frames (easy / hard settings) and an optional real-data loader.

Everything returned is in the vehicle frame (x forward, y left, z up). Written for the Day 22
lab on top of the vendored AI20K-AV-SIM modules (tác giả: anh Mậu Dũng, MIT licence).
"""
from __future__ import annotations

import math
import os

import numpy as np

from .discover import load_sequence
from .once import _rotate_box, _rotate_points, drop_ego_labels, parse_bin, parse_labels, stamp_of
from .synthetic import generate_sequence, write_sequence

__all__ = ["SETTINGS", "synthetic_params", "synthetic_frames", "write_synthetic", "load_real"]

# Generator options (see synthetic.SYNTH_DEFAULTS). "easy" keeps the av-sim defaults.
SETTINGS = {
    "easy": {"noise": 0.02, "n_moving": 5, "n_parked": 4, "n_poles": 120},
    "hard": {"noise": 0.06, "n_moving": 10, "n_parked": 8, "n_poles": 200},
}
ONCE_YAW = math.pi / 2  # the synthetic sequence uses the ONCE sensor axes


def synthetic_params(seed: int, setting: str = "easy", frames: int = 6) -> dict:
    """Generator options for one run (explicit seed; no hidden randomness)."""
    if setting not in SETTINGS:
        raise ValueError(f"setting must be one of {sorted(SETTINGS)}, got {setting!r}")
    return dict(SETTINGS[setting], seed=int(seed), frames=int(frames))


def synthetic_frames(seed: int, setting: str = "easy", frames: int = 6):
    """Generate a sequence in memory and return ``[{index, ms, t, xyz, labels}]`` (vehicle frame)."""
    g = generate_sequence(**synthetic_params(seed, setting, frames))
    out = []
    for k, ms in enumerate(g["truth"]["stamps"]):
        xyz, _ = parse_bin(g["files"][f"synthetic/sequence_01/lidar/{ms}.bin"])
        labels = parse_labels(g["files"][f"synthetic/sequence_01/labels/{ms}.txt"])
        out.append({"index": k, "ms": ms, "t": g["truth"]["poses"][k]["t"], "xyz": _rotate_points(xyz, ONCE_YAW),
                    "labels": drop_ego_labels([_rotate_box(b, ONCE_YAW) for b in labels])})
    return out


def write_synthetic(out_dir: str, seed: int, setting: str = "easy", frames: int = 12) -> str:
    """Write a ONCE-style folder (calib.json, lidar/*.bin, labels/*.txt) for the browser viewer; returns its path."""
    write_sequence(out_dir, **synthetic_params(seed, setting, frames))
    return os.path.join(out_dir, "synthetic", "sequence_01")


def load_real(path: str, labels: str | None = None, which=0, max_frames: int | None = None, axes="auto"):
    """Load a real ONCE-style sequence (read-only) as ``[{index, ms, t, xyz, labels, has_labels}]``.

    has_labels distinguishes a missing label file from a labeled frame with no objects.

    Args:
        path: A sequence folder (calib.json + lidar/) or a parent of several sequences.
        labels: Optional folder with ``<ms>.txt`` labels when they live outside ``path``
            (e.g. ``$VF_LABELS/sequence_01``). Otherwise ``labels/`` or a sibling
            ``Labels-*/<sequence>`` tree is used, as in the av-sim loader.
        which: Sequence index or name when ``path`` holds several.
        max_frames: Keep only the first frames (None = all).
        axes: ``"auto"`` (from the front camera), ``"once"`` or ``"kitti"``.
    """
    seq = load_sequence(path, which=which, axes=axes)
    lab_map = {}
    if labels:
        for f in sorted(os.listdir(labels)):
            s = stamp_of(f)
            if s is not None and f.endswith(".txt"):
                lab_map[s] = os.path.join(labels, f)
    n = len(seq) if max_frames is None else min(len(seq), int(max_frames))
    out = []
    for i in range(n):
        f = seq.frame(i)
        boxes = f["labels"]
        has_labels = seq.info["frames"][i]["labels"] is not None
        if labels:
            lp = lab_map.get(f["ms"])
            has_labels = lp is not None
            boxes = []
            if lp:
                with open(lp, encoding="utf-8") as fh:
                    boxes = drop_ego_labels([_rotate_box(b, seq.axes["yaw"]) for b in parse_labels(fh.read())])
        out.append({"index": i, "ms": f["ms"], "t": f["t"], "xyz": np.asarray(f["xyz"], np.float32),
                    "labels": boxes, "has_labels": has_labels})
    return out
