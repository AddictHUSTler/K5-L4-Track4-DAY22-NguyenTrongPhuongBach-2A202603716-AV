"""Tests of the PROVIDED code (vendored av-sim modules and lab helpers).

They must pass in both the coach and the student copy: nothing here calls a TODO function.
Reference values come from the av-sim test suite (python/tests/test_realdata.py).
"""
import itertools
import math

import numpy as np
import pytest

from lidarlab import data as D
from lidarlab.discover import load_sequence
from lidarlab.faults import apply_fault
from lidarlab.ground import ransac_ground_js
from lidarlab.hungarian import hungarian
from lidarlab.jsrng import JsRng, hash_seed
from lidarlab.nn import Grid2D
from lidarlab.once import (_rotate_box, _rotate_points, box_to_sensor, detect_axes, encode_bin, format_labels,
                           parse_bin, parse_calib, parse_labels)
from lidarlab.perception import cluster_grid, fit_aabb, points_in_box, visible_labels
from lidarlab.project import make_camera, monotonic_radius
from lidarlab.synthetic import synthetic_calib, write_sequence

ONCE = {"name": "once", "yaw": math.pi / 2}


def test_rng_is_bit_compatible_with_javascript():
    assert hash_seed("abc") == 4041025713
    assert hash_seed(1, "x", 2) == 522071608
    r = JsRng("abc")
    got = [r.next(), r.next(), r.gauss(), r.gauss(), r.gauss(), r.next()]
    ref = [0.23075475450605154, 0.0878534815274179, -0.15625224402681476, -1.3639334274878685, -1.3687835325146658, 0.9901708529796451]
    assert got == ref
    r = JsRng("abc")
    assert list(r.uniforms(2)) + list(r.gaussians(3)) + [r.next()] == ref


def test_parse_round_trip_and_axes():
    xyz = np.array([[1, 2, 3], [-4.5, 0.25, 7]], np.float32)
    p, inten = parse_bin(encode_bin(xyz, [0.5, 1]))
    assert np.array_equal(p, xyz) and list(inten) == [0.5, 1.0]
    boxes = parse_labels("# c\n1 2 -1 4.5 1.9 1.5 4.71 1\nbad\n3 4 -1 0.6 0.6 1.7 0.1 5\n")
    assert [b["cls"] for b in boxes] == [1, 5]
    assert parse_labels(format_labels(boxes))[0]["yaw"] == pytest.approx(4.71)
    ax = detect_axes(parse_calib(synthetic_calib()))
    assert ax["name"] == "once" and ax["yaw"] == pytest.approx(math.pi / 2)


def test_provided_rotation_helpers():
    v = _rotate_points(np.array([[0, -10, 1], [5, 0, 0]], np.float32), math.pi / 2)
    assert v.dtype == np.float32 and v.tolist() == [[10, 0, 1], [0, 5, 0]]
    b = _rotate_box({"x": 2, "y": -20, "z": -1, "len": 4, "wid": 2, "hgt": 1.5, "yaw": 1.5 * math.pi, "cls": 1}, math.pi / 2)
    assert (b["x"], b["y"], b["yaw"]) == pytest.approx((20, 2, 0), abs=1e-9)
    assert box_to_sensor(b, ONCE)["yaw"] == pytest.approx(1.5 * math.pi)


def test_discover_with_sibling_labels(tmp_path):
    g = write_sequence(str(tmp_path), prefix="Data-X/sequence_02", labels_dir="sibling", frames=3, ground_pts=300)
    assert any(k.startswith("Labels/sequence_02/") for k in g["files"])
    seq = load_sequence(str(tmp_path), which="sequence_02")
    assert seq.info["labels_root"] == "Labels/sequence_02"
    assert seq.info["missing"]["labels"] == [] and len(seq) == 3
    f0 = seq.frame(0)
    truth = g["truth"]["objects"][0]
    assert len(f0["labels"]) == len(truth)
    assert f0["labels"][0]["x"] == pytest.approx(truth[0]["x"], abs=1e-4)


def test_load_real_matches_in_memory_frames(tmp_path):
    path = D.write_synthetic(str(tmp_path), seed=2, setting="easy", frames=3)
    real = D.load_real(path)
    mem = D.synthetic_frames(2, "easy", 3)
    assert len(real) == 3
    for a, b in zip(real, mem):
        assert np.allclose(a["xyz"], b["xyz"], atol=1e-5)
        assert len(a["labels"]) == len(b["labels"])


def test_synthetic_is_deterministic_and_settings_differ():
    a = D.synthetic_frames(0, "easy", 2)
    b = D.synthetic_frames(0, "easy", 2)
    c = D.synthetic_frames(1, "easy", 2)
    h = D.synthetic_frames(0, "hard", 2)
    assert a[0]["xyz"].tobytes() == b[0]["xyz"].tobytes()
    assert a[0]["xyz"].tobytes() != c[0]["xyz"].tobytes()
    assert len(h[0]["labels"]) > len(a[0]["labels"])
    with pytest.raises(ValueError):
        D.synthetic_params(0, "medium")


def test_js_ransac_finds_the_ground():
    f = D.synthetic_frames(0, "easy", 1)[0]
    g = ransac_ground_js(f["xyz"])
    assert g["normal"][2] > 0.99
    assert g["d"] == pytest.approx(1.8, abs=0.05)  # lidar 1.8 m above the road
    assert g["height"].shape == (len(f["xyz"]),) and g["height"].dtype == np.float32


def test_hungarian_matches_brute_force():
    rng = np.random.default_rng(3)
    for _ in range(20):
        M = rng.integers(0, 20, (4, 4)).astype(float)
        best = min(sum(M[i, p[i]] for i in range(4)) for p in itertools.permutations(range(4)))
        assert hungarian(M.tolist())["total"] == best
    assert hungarian([[1, 9], [9, 1], [5, 5]])["row_to_col"] == [0, 1, -1]
    gated = hungarian([[1, math.inf], [math.inf, math.inf]])
    assert [tuple(p) for p in gated["pairs"]] == [(0, 0)] and gated["row_to_col"] == [0, -1]


def test_cluster_grid_separates_blobs():
    rng = np.random.default_rng(0)
    a = rng.normal([5, 0, 0], 0.2, (50, 3))
    b = rng.normal([10, 5, 0], 0.2, (50, 3))
    lone = np.array([[20.0, -20.0, 0.0]])
    p = np.vstack([a, b, lone]).astype(np.float32)
    cl = cluster_grid(p, np.ones(len(p), bool), cell=0.3, reach=1, min_pts=5)
    assert cl["n"] == 2
    assert len(set(cl["label"][:50])) == 1 and len(set(cl["label"][50:100])) == 1
    assert cl["label"][0] != cl["label"][50] and cl["label"][-1] == -1
    masked = cluster_grid(p, np.r_[np.ones(50, bool), np.zeros(51, bool)], cell=0.3, reach=1, min_pts=5)
    assert masked["n"] == 1 and (masked["label"][50:] == -1).all()


def test_grid2d_numpy_matches_scipy():
    rng = np.random.default_rng(5)
    x, y = rng.uniform(0, 10, 400), rng.uniform(0, 10, 400)
    for use in (True, False):
        g = Grid2D(x, y, cell=0.5, use_scipy=use)
        idx, ok = g.radius_padded(0.5)
        sets = [set(idx[i][ok[i]].tolist()) for i in range(len(x))]
        if use:
            ref = sets
    d2 = (x[:, None] - x[None, :]) ** 2 + (y[:, None] - y[None, :]) ** 2
    brute = [set(np.nonzero(d2[i] <= 0.25)[0].tolist()) for i in range(len(x))]
    assert ref == brute and sets == brute


def test_camera_helpers():
    assert monotonic_radius([0, 0, 0, 0, 0]) == 4.0
    # k1 = -0.5: d/dr r(1 + k1 r^2) = 1 - 1.5 r^2 drops to 0.05 near r = 0.796
    assert monotonic_radius([-0.5, 0, 0, 0, 0]) == pytest.approx(0.79, abs=0.011)
    calib = parse_calib(synthetic_calib())
    cam = make_camera(calib["cameras"]["cam01"], ONCE)
    T = cam["cam_from_vehicle"]
    assert np.allclose(T @ cam["vehicle_from_cam"], np.eye(4))
    assert cam["width"] == 1920 and cam["height"] == 1020


def test_fit_aabb_and_points_in_box():
    b = fit_aabb([0, 4, 4, 0], [0, 0, 2, 2])
    assert (b["x"], b["y"], b["len"], b["wid"], b["yaw"]) == pytest.approx((2, 1, 4, 2, 0))
    b = fit_aabb([0, 1, 1, 0], [0, 0, 5, 5])
    assert b["len"] == pytest.approx(5) and b["yaw"] == pytest.approx(math.pi / 2)
    box = {"x": 0, "y": 0, "z": 0, "len": 4, "wid": 2, "hgt": 2, "yaw": math.pi / 2}
    pts = np.array([[0, 1.9, 0], [1.9, 0, 0], [0, 0, 0]], np.float32)
    assert points_in_box(pts, box).tolist() == [True, False, True]
    vis, counts = visible_labels(pts, [box], 2)
    assert counts == [2] and len(vis) == 1


def test_faults_are_deterministic():
    p = D.synthetic_frames(0, "easy", 1)[0]["xyz"]
    for kind, level in (("noise", 0.1), ("dropout", 0.5), ("sector", 90)):
        a, b = apply_fault(p, kind, level, seed=7), apply_fault(p, kind, level, seed=7)
        assert a.tobytes() == b.tobytes()
    assert len(apply_fault(p, "dropout", 0.5, seed=1)) == pytest.approx(len(p) / 2, rel=0.05)
    assert apply_fault(p, "none", 0).tobytes() == p.tobytes()
    with pytest.raises(ValueError):
        apply_fault(p, "rain", 1.0)
