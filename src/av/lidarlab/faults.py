"""Simple LiDAR faults for the robustness step (NumPy, explicit seed). Written for the Day 22 lab.

Extended for Day 22 with an ``"extrinsic"`` fault (a LiDAR-to-camera calibration error). It does not
change the point cloud: it perturbs the transform used to project LiDAR boxes into the image, so it is
applied through ``make_camera(..., extrinsic_delta=extrinsic_delta(dt, yaw_deg))``.
"""
from __future__ import annotations

import math

import numpy as np

__all__ = ["add_noise", "dropout", "sector_dropout", "extrinsic_delta", "apply_fault", "EXTRINSIC_LEVELS"]

EXTRINSIC_LEVELS = ((0.1, 2.0), (0.2, 5.0))  # (translation dt in m, yaw in degrees) used by the lab sweep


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


def extrinsic_delta(dt: float, yaw_deg: float):
    """4x4 perturbation of the LiDAR-to-camera transform, expressed in the camera frame.

    Rotation ``yaw_deg`` about the camera y axis (vertical: the camera y axis points down) and translation
    ``dt`` metres along the camera x axis (to the right). Pass it as ``make_camera(..., extrinsic_delta=...)``;
    it is left-multiplied onto ``cam_from_vehicle``. A pure yaw of ``a`` degrees moves every pixel by about
    ``f * tan(a)`` (about 35 px for a = 2 deg and f = 1000), whatever the depth.
    """
    a = math.radians(yaw_deg)
    c, s = math.cos(a), math.sin(a)
    T = np.eye(4)
    T[:3, :3] = [[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]]
    T[0, 3] = dt
    return T


def apply_fault(xyz, kind: str, level: float, seed: int = 0):
    """``kind`` in {"none", "noise", "dropout", "sector", "extrinsic"}; ``level`` = sigma (m), rate, sector width (deg).

    ``"extrinsic"`` is a calibration fault: the points are returned unchanged and the error is applied to the
    camera with :func:`extrinsic_delta`.
    """
    if kind == "extrinsic":
        return np.asarray(xyz, np.float32)
    if kind == "none" or level == 0:
        return np.asarray(xyz, np.float32)
    if kind == "noise":
        return add_noise(xyz, level, seed)
    if kind == "dropout":
        return dropout(xyz, level, seed)
    if kind == "sector":
        return sector_dropout(xyz, level, seed)
    raise ValueError(f"unknown fault {kind!r}")
