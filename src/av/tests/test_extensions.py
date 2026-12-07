"""Tests for the Day 22 extensions: extrinsic fault, late fusion, reliability flag (bonus C), occupancy grid (bonus D).

Fusion tests need TODO 8 (iou_2d); the reliability test is skipped until bonus C is written.
"""
import numpy as np
import pytest

from lidarlab import data as D
from lidarlab.faults import apply_fault, extrinsic_delta
from lidarlab.fusion import box_2d, camera_detections, fuse
from lidarlab.occupancy import FREE, OCCUPIED, UNKNOWN, occupancy_grid
from lidarlab.perception import run_pipeline, visible_labels
from lidarlab.project import default_camera, project_points


def _frame():
    f = D.synthetic_frames(0, "easy", 6)[0]  # same frames as run_all (6 per sequence)
    return f, visible_labels(f["xyz"], f["labels"], 5)[0]


def test_extrinsic_delta_is_rigid_and_identity_at_zero():
    assert np.allclose(extrinsic_delta(0.0, 0.0), np.eye(4))
    T = extrinsic_delta(0.2, 5.0)
    assert np.allclose(T[:3, :3] @ T[:3, :3].T, np.eye(3)) and np.isclose(np.linalg.det(T[:3, :3]), 1.0)
    assert T[0, 3] == pytest.approx(0.2)
    p = np.random.default_rng(0).normal(size=(5, 3)).astype(np.float32)
    assert apply_fault(p, "extrinsic", 1.0).tobytes() == p.tobytes()  # calibration fault: points untouched


def test_extrinsic_yaw_shifts_pixels_by_about_f_tan_yaw():
    cam0 = default_camera()
    cam1 = default_camera(extrinsic_delta=extrinsic_delta(0.0, 2.0))
    pts = np.array([[20.0, 0.0, -1.0], [40.0, 0.0, -1.0]])  # straight ahead, two depths
    u0, _, ok0 = project_points(cam0, pts, clip=False)
    u1, _, ok1 = project_points(cam1, pts, clip=False)
    assert ok0.all() and ok1.all()
    shift = np.abs(u1[:, 0] - u0[:, 0])
    assert np.allclose(shift, shift[0], rtol=0.1)  # nearly depth independent
    assert 30 < shift[0] < 45  # 1000 * tan(2 deg) = 35 px, a little different under distortion


def test_camera_detections_deterministic_and_fusion_filters_clutter():
    f, vis = _frame()
    cam = default_camera()
    a, b = camera_detections(cam, vis, seed=3), camera_detections(cam, vis, seed=3)
    assert a == b and len(a) > 0
    assert camera_detections(cam, vis, seed=4) != a
    dets = run_pipeline(f["xyz"])["detections"]
    kept, st = fuse(cam, dets, a)
    assert len(kept) <= len(dets) and st["n_matched"] <= st["n_in_fov"]
    assert fuse(cam, dets, [], keep_outside_fov=True)[0] == [d for d in dets if box_2d(cam, d) is None]  # no camera box: only out-of-view stay
    perfect = [box_2d(cam, b) for b in vis if box_2d(cam, b) is not None]
    _, st2 = fuse(cam, vis, perfect)  # GT boxes as "detections" and exact camera boxes: all match
    assert st2["cam_match_rate"] == 1.0


def test_reliability_flag_bonus_c():
    from lidarlab.reliability import reliability_flag

    try:
        reliability_flag({"point_retention": 1.0, "ground_inlier_ratio": 1.0, "fusion_match_rate": 1.0})
    except NotImplementedError:
        pytest.skip("bonus C not implemented")
    ok = {"point_retention": 1.0, "ground_inlier_ratio": 0.9, "fusion_match_rate": 0.95}
    assert reliability_flag(ok) == "NORMAL"
    assert reliability_flag(dict(ok, point_retention=0.7)) == "DEGRADED"
    assert reliability_flag(dict(ok, point_retention=0.3)) == "UNRELIABLE"
    assert reliability_flag(dict(ok, fusion_match_rate=None)) == "NORMAL"  # missing signal skipped
    assert reliability_flag(dict(ok, ground_inlier_ratio=0.2, point_retention=0.7)) == "UNRELIABLE"  # worst signal wins


def test_occupancy_grid_free_occupied_unknown():
    f = D.synthetic_frames(0, "easy", 6)[0]
    r = run_pipeline(f["xyz"])
    g = occupancy_grid(f["xyz"], r["ground"])
    assert g.shape == (200, 200) and {UNKNOWN, FREE, OCCUPIED} == set(np.unique(g).tolist())
    b = f["labels"][0]
    ix, iy = int((b["x"] + 50) / 0.5), int((b["y"] + 50) / 0.5)
    assert g[ix, iy] in (OCCUPIED, UNKNOWN)  # the object's own cell is never "free"
