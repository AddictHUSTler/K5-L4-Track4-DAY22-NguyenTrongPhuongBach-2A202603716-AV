"""Real RGB-D frames: a small committed subset of TUM RGB-D freiburg1_xyz (CC BY 4.0).

Sturm et al., "A Benchmark for the Evaluation of RGB-D SLAM Systems", IROS 2012.
https://cvg.cit.tum.de/data/datasets/rgbd-dataset  (file formats: .../rgbd-dataset/file_formats)
- depth PNG: 16-bit, value / 5000 = metres, 0 = no measurement (Kinect v1, registered to RGB)
- freiburg1 intrinsics: fx 517.3, fy 516.5, cx 318.6, cy 255.3 (640 x 480). The images are not
  undistorted (d0 0.2624, d1 -0.9531 ...); this lab ignores distortion, which is small near the centre.
- RGB/depth pairs were matched with the dataset's associate.py rule (|t_rgb - t_depth| < 0.02 s).
The lab works at half resolution (320 x 240): every second pixel, intrinsics halved.
"""
import csv
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent / "tum_sample"
FULL_K = np.array([[517.3, 0, 318.6], [0, 516.5, 255.3], [0, 0, 1.0]])
DEPTH_SCALE = 5000.0


def intrinsics(step=2):
    K = FULL_K.copy()
    K[:2] /= step
    return K


def frames(root=ROOT):
    """Rows of manifest.csv: timestamp_rgb, rgb, timestamp_depth, depth (paths relative to root)."""
    with (Path(root) / "manifest.csv").open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def load(row, root=ROOT, step=2):
    """(rgb uint8 H x W x 3, depth float metres with NaN = missing) at 1/step resolution."""
    from PIL import Image
    rgb = np.asarray(Image.open(Path(root) / row["rgb"]).convert("RGB"))[::step, ::step]
    raw = np.asarray(Image.open(Path(root) / row["depth"]), dtype=np.float64)[::step, ::step]
    depth = np.where(raw > 0, raw / DEPTH_SCALE, np.nan)
    return np.ascontiguousarray(rgb), depth


def sample_sparse(depth, fraction, seed):
    """Keep a random fraction of the valid depth pixels (NaN elsewhere): simulated sparse LiDAR/ToF."""
    rng = np.random.default_rng(seed)
    v, u = np.nonzero(np.isfinite(depth))
    keep = rng.random(len(v)) < fraction
    sparse = np.full(depth.shape, np.nan)
    sparse[v[keep], u[keep]] = depth[v[keep], u[keep]]
    return sparse


def interpolate(sparse, method):
    """Fill a sparse depth map with scipy griddata ('nearest' or 'linear'; linear falls back to
    nearest outside the convex hull of the samples)."""
    from scipy.interpolate import griddata
    v, u = np.nonzero(np.isfinite(sparse))
    grid_v, grid_u = np.mgrid[0:sparse.shape[0], 0:sparse.shape[1]]
    near = griddata((v, u), sparse[v, u], (grid_v, grid_u), method="nearest")
    if method == "nearest":
        return near
    linear = griddata((v, u), sparse[v, u], (grid_v, grid_u), method="linear")
    return np.where(np.isfinite(linear), linear, near)
