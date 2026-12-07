"""Tests of the 8 TODOs. In the student copy every test here fails with NotImplementedError
until the matching TODO is written. Run one TODO:  python -m pytest -q tests/test_todos.py -k todo3
"""
import json
import math
import os

import numpy as np
import pytest

from lidarlab import data as D
from lidarlab.ground import ransac_ground, ransac_ground_js
from lidarlab.once import box_to_vehicle, parse_calib, points_to_vehicle, resolve_axes, wrap_pi
from lidarlab.perception import (_clip, bev_corners, dbscan, evaluate_detections, fit_lshape, iou_bev, run_pipeline,
                                 visible_labels)
from lidarlab.fusion import iou_2d
from lidarlab.project import make_camera, project_points

ONCE = {"name": "once", "yaw": math.pi / 2}
KITTI = {"name": "kitti", "yaw": 0.0}
FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "projection.json")


# ----------------------------------------------------------------------------- TODO 1

def test_todo1_points_to_vehicle():
    v = points_to_vehicle(np.array([[0, -10, 1], [5, 0, 0]], np.float32), ONCE)
    assert v.dtype == np.float32 and v.shape == (2, 3)
    assert v.tolist() == [[10, 0, 1], [0, 5, 0]]  # exact: _rot snaps cos(pi/2) to 0
    p = np.array([[1.5, -2.0, 0.3]], np.float32)
    assert np.array_equal(points_to_vehicle(p, KITTI), p)
    q = points_to_vehicle(p, {"yaw": math.pi / 6})
    assert q[0, :2] == pytest.approx([1.5 * math.cos(math.pi / 6) + 2.0 * 0.5, 1.5 * 0.5 - 2.0 * math.cos(math.pi / 6)], abs=1e-6)
    assert points_to_vehicle(np.zeros((0, 3)), ONCE).shape == (0, 3)


def test_todo1_box_to_vehicle():
    b = {"x": 2, "y": -20, "z": -1, "len": 4, "wid": 2, "hgt": 1.5, "yaw": 1.5 * math.pi, "cls": 1}
    v = box_to_vehicle(b, ONCE)
    assert (v["x"], v["y"], v["yaw"]) == pytest.approx((20, 2, 0), abs=1e-9)
    assert (v["z"], v["len"], v["wid"], v["hgt"], v["cls"]) == (-1, 4, 2, 1.5, 1)
    assert b["x"] == 2 and b["yaw"] == 1.5 * math.pi  # input not modified
    w = box_to_vehicle(dict(b, yaw=3.0), ONCE)
    assert -math.pi <= w["yaw"] <= math.pi and w["yaw"] == pytest.approx(wrap_pi(3.0 + math.pi / 2))


# ----------------------------------------------------------------------------- TODO 2

def test_todo2_ransac_finds_synthetic_road():
    # the synthetic road is flat, 1.8 m below the LiDAR: normal (0, 0, 1), d = 1.8
    for setting in ("easy", "hard"):
        for seed in (0, 1):
            for f in D.synthetic_frames(seed, setting, 3):
                g = ransac_ground(f["xyz"], iters=300)
                assert set(g) >= {"normal", "d", "inliers", "candidates", "height"}
                assert np.linalg.norm(g["normal"]) == pytest.approx(1, abs=1e-6) and g["normal"][2] > 0
                assert math.degrees(math.acos(min(1.0, g["normal"][2]))) < 1.0
                assert g["d"] == pytest.approx(1.8, abs=0.05)
                assert g["height"].dtype == np.float32 and g["height"].shape == (len(f["xyz"]),)
                ref = ransac_ground_js(f["xyz"])  # same candidate rule (radius + stride) as the reference
                assert g["candidates"] == ref["candidates"]
                assert 0 < g["inliers"] <= g["candidates"]


def test_todo2_tilted_plane_with_outliers_and_seed():
    rng = np.random.default_rng(0)
    n = 4000
    x, y = rng.uniform(-20, 20, n), rng.uniform(-20, 20, n)
    z = 0.05 * x - 0.02 * y - 1.7 + rng.normal(0, 0.02, n)
    out = rng.uniform([-20, -20, -1], [20, 20, 2], (1500, 3))  # boxes, poles, noise above the road
    p = np.vstack([np.c_[x, y, z], out]).astype(np.float32)
    g = ransac_ground(p, seed=3)
    nz = np.array([-0.05, 0.02, 1.0]) / math.sqrt(0.05 ** 2 + 0.02 ** 2 + 1)
    assert np.dot(g["normal"], nz) > math.cos(math.radians(0.5))
    assert g["d"] == pytest.approx(1.7 / math.sqrt(0.05 ** 2 + 0.02 ** 2 + 1), abs=0.02)
    assert float(np.mean(np.abs(g["height"][:n]))) < 0.05
    again = ransac_ground(p, seed=3)
    assert again["d"] == g["d"] and again["inliers"] == g["inliers"]


def test_todo2_fallback_when_no_flat_plane():
    rng = np.random.default_rng(1)
    z = rng.uniform(0, 3, 500)
    wall = np.c_[np.full(500, 5.0), rng.uniform(-5, 5, 500), z].astype(np.float32)  # only a vertical wall
    g = ransac_ground(wall)
    assert g["inliers"] == 0  # no plane flat enough: fall back to the 5th percentile of z
    assert g["normal"][2] >= 0.95 and np.linalg.norm(g["normal"]) == pytest.approx(1, abs=1e-6)
    # (the least-squares refit of step 4 still runs on the fallback inliers, so the plane can tilt slightly)
    h = wall.astype(np.float64) @ np.array(g["normal"]) + g["d"]
    assert np.allclose(g["height"], h, atol=1e-4)
    # with fewer than 3 candidates there is no RANSAC and no refit: exactly the fallback plane
    two = np.array([[1.0, 0, -1.7], [2.0, 0, -1.9]], dtype=np.float32)
    g2 = ransac_ground(two)
    assert g2["inliers"] == 0 and g2["normal"] == pytest.approx([0, 0, 1])
    assert g2["d"] == pytest.approx(-float(np.percentile(two[:, 2].astype(np.float64), 5)), abs=1e-6)


# ----------------------------------------------------------------------------- TODO 3

def _brute_dbscan(p, eps, min_pts):
    d2 = ((p[:, None, :2] - p[None, :, :2]) ** 2).sum(-1)
    nb = [np.nonzero(d2[i] <= eps * eps)[0] for i in range(len(p))]
    core = np.array([len(v) >= min_pts for v in nb])
    comp = -np.ones(len(p), int)
    c = 0
    for i in range(len(p)):
        if core[i] and comp[i] < 0:
            stack = [i]
            comp[i] = c
            while stack:
                j = stack.pop()
                for q in nb[j]:
                    if core[q] and comp[q] < 0:
                        comp[q] = c
                        stack.append(q)
            c += 1
    return nb, core, comp


def _blobs(seed=0):
    rng = np.random.default_rng(seed)
    parts = [rng.normal(c, s, (k, 3)) for c, s, k in (([5, 0, 0], 0.25, 60), ([9, 4, 0], 0.3, 50), ([5, 1.2, 0], 0.2, 25))]
    parts.append(rng.uniform([-10, -10, 0], [20, 20, 1], (40, 3)))  # sparse noise
    return np.vstack(parts).astype(np.float32)


def test_todo3_dbscan_matches_definition():
    p = _blobs()
    eps, min_pts = 0.5, 4
    res = dbscan(p, np.ones(len(p), bool), eps=eps, min_pts=min_pts, min_cluster=1)
    lab = np.asarray(res["label"])
    assert lab.shape == (len(p),) and set(res) >= {"label", "members", "n"}
    nb, core, comp = _brute_dbscan(p.astype(np.float64), eps, min_pts)
    # core points: same partition as the connected components of the core graph
    pairs = {}
    for i in np.nonzero(core)[0]:
        pairs.setdefault(comp[i], set()).add(lab[i])
    assert all(len(v) == 1 for v in pairs.values())
    assert len({next(iter(v)) for v in pairs.values()}) == len(pairs)
    assert res["n"] == len(pairs)
    for i in range(len(p)):
        if core[i]:
            continue
        core_nb = [q for q in nb[i] if core[q]]
        if core_nb:  # border point: joins the cluster of one of its core neighbours
            assert lab[i] in {lab[q] for q in core_nb}
        else:  # noise
            assert lab[i] == -1


def test_todo3_mask_and_min_cluster():
    p = _blobs(1)
    mask = np.ones(len(p), bool)
    mask[60:110] = False  # hide the second blob
    res = dbscan(p, mask, eps=0.5, min_pts=4, min_cluster=30)
    lab = np.asarray(res["label"])
    assert (lab[~mask] == -1).all()
    assert all(len(m) >= 30 for m in res["members"])
    assert sorted(set(lab[lab >= 0].tolist())) == list(range(res["n"]))
    assert dbscan(p, np.zeros(len(p), bool))["n"] == 0


# ----------------------------------------------------------------------------- TODO 4

def _lshape_points(x, y, length, width, yaw, n=200, noise=0.02, seed=0):
    """Points on the two sides of a box that face a sensor at the origin."""
    rng = np.random.default_rng(seed)
    c, s = math.cos(yaw), math.sin(yaw)
    u = rng.uniform(-length / 2, length / 2, n)
    v = rng.uniform(-width / 2, width / 2, n // 2)
    # the sensor is at the origin; pick the near long side and the near short side
    sx = -1.0 if (c * x + s * y) > 0 else 1.0
    sy = -1.0 if (-s * x + c * y) > 0 else 1.0
    loc = np.r_[np.c_[u, np.full(n, sy * width / 2)], np.c_[np.full(n // 2, sx * length / 2), v]]
    loc += rng.normal(0, noise, loc.shape)
    return x + c * loc[:, 0] - s * loc[:, 1], y + s * loc[:, 0] + c * loc[:, 1]


@pytest.mark.parametrize("yaw", [0.0, 0.3, -0.7, 1.2])
def test_todo4_lshape_recovers_box(yaw):
    xs, ys = _lshape_points(12.0, 4.0, 4.5, 1.8, yaw)
    r = fit_lshape(xs, ys)
    assert set(r) >= {"x", "y", "len", "wid", "yaw", "score"}
    assert -math.pi / 2 < r["yaw"] <= math.pi / 2
    dyaw = abs(wrap_pi(2 * (r["yaw"] - yaw))) / 2  # box yaw is defined modulo pi
    assert math.degrees(dyaw) < 2.0
    assert r["len"] == pytest.approx(4.5, abs=0.15) and r["wid"] == pytest.approx(1.8, abs=0.15)
    assert math.hypot(r["x"] - 12.0, r["y"] - 4.0) < 0.15


def test_todo4_lshape_beats_axis_aligned_on_rotated_car():
    from lidarlab.perception import fit_aabb
    truth = {"x": 10.0, "y": -3.0, "len": 4.5, "wid": 1.8, "yaw": 0.6}
    xs, ys = _lshape_points(truth["x"], truth["y"], truth["len"], truth["wid"], truth["yaw"])
    l, a = fit_lshape(xs, ys), fit_aabb(xs, ys)
    def area_overlap(b):  # Monte Carlo IoU, independent of TODO 5
        return _mc_iou(b, truth)
    assert area_overlap(l) > 0.85 and area_overlap(l) > area_overlap(a) + 0.2


# ----------------------------------------------------------------------------- TODO 5

def _mc_iou(a, b, n=400):
    pts = np.array(bev_corners(a) + bev_corners(b))
    lo, hi = pts.min(0), pts.max(0)
    gx, gy = np.meshgrid(np.linspace(lo[0], hi[0], n), np.linspace(lo[1], hi[1], n))

    def inside(bx):
        c, s = math.cos(bx["yaw"]), math.sin(bx["yaw"])
        dx, dy = gx - bx["x"], gy - bx["y"]
        return (np.abs(c * dx + s * dy) <= bx["len"] / 2) & (np.abs(-s * dx + c * dy) <= bx["wid"] / 2)

    ia, ib = inside(a), inside(b)
    return (ia & ib).sum() / max(1, (ia | ib).sum())


def test_todo5_clip_squares():
    sq = [(0, 0), (2, 0), (2, 2), (0, 2)]
    moved = [(1, 1), (3, 1), (3, 3), (1, 3)]
    poly = _clip(sq, moved)
    assert len(poly) >= 4
    xs, ys = zip(*poly)
    assert min(xs) == pytest.approx(1) and max(xs) == pytest.approx(2)
    assert min(ys) == pytest.approx(1) and max(ys) == pytest.approx(2)
    assert _clip(sq, [(5, 5), (6, 5), (6, 6), (5, 6)]) == []


def test_todo5_iou_cases():
    a = {"x": 0, "y": 0, "len": 4, "wid": 2, "yaw": 0}
    assert iou_bev(a, dict(a)) == pytest.approx(1.0)
    assert iou_bev(a, dict(a, x=2)) == pytest.approx(1 / 3)
    assert iou_bev(a, dict(a, x=10)) == 0.0
    small = {"x": 0.5, "y": 0, "len": 2, "wid": 1, "yaw": 0}
    assert iou_bev(a, small) == pytest.approx(2 / 8)
    assert iou_bev(a, dict(a, yaw=math.pi)) == pytest.approx(1.0)  # same rectangle, heading flipped
    assert iou_bev(a, small) == pytest.approx(iou_bev(small, a))


@pytest.mark.parametrize("seed", range(5))
def test_todo5_rotated_matches_monte_carlo(seed):
    rng = np.random.default_rng(seed)
    a = {"x": 0.0, "y": 0.0, "len": float(rng.uniform(2, 5)), "wid": float(rng.uniform(1, 2)), "yaw": float(rng.uniform(-3, 3))}
    b = {"x": float(rng.uniform(-1, 1)), "y": float(rng.uniform(-1, 1)), "len": float(rng.uniform(2, 5)), "wid": float(rng.uniform(1, 2)),
         "yaw": float(rng.uniform(-3, 3))}
    assert iou_bev(a, b) == pytest.approx(_mc_iou(a, b), abs=0.01)


# ----------------------------------------------------------------------------- TODO 6

def _box(x, y, len_=4.0, wid=2.0, yaw=0.0):
    return {"x": x, "y": y, "len": len_, "wid": wid, "yaw": yaw}


def test_todo6_hungarian_beats_greedy():
    gts = [_box(0, 0), _box(2.1, 0)]
    dets = [_box(1.0, 0), _box(-1.9, 0)]  # greedy would take det0-gt0 (1.0 m) and leave det1 with nothing
    e = evaluate_detections(dets, gts, max_dist=2.0)
    assert set(e) >= {"tp", "fp", "fn", "precision", "recall", "mean_iou"}
    assert sorted((m["det"], m["gt"]) for m in e["tp"]) == [(0, 1), (1, 0)]
    assert e["fp"] == [] and e["fn"] == []
    assert e["precision"] == 1.0 and e["recall"] == 1.0
    m = {mm["det"]: mm for mm in e["tp"]}
    assert m[0]["dist"] == pytest.approx(1.1) and m[1]["dist"] == pytest.approx(1.9)
    assert m[0]["iou"] == pytest.approx(iou_bev(dets[0], gts[1]))
    assert e["mean_iou"] == pytest.approx((m[0]["iou"] + m[1]["iou"]) / 2)


def test_todo6_gate_range_and_empty():
    gts = [_box(10, 0), _box(60, 0)]
    dets = [_box(12.5, 0), _box(30, 5)]
    e = evaluate_detections(dets, gts, max_dist=2.0, max_range=50)
    assert e["tp"] == [] and e["fp"] == [0, 1] and e["fn"] == [0]  # gt at 60 m is out of range, not a miss
    assert e["precision"] == 0.0 and e["recall"] == 0.0 and e["mean_iou"] == 0.0
    e = evaluate_detections(dets, gts, max_dist=4.0, max_range=50)
    assert [(m["det"], m["gt"]) for m in e["tp"]] == [(0, 0)] and e["fp"] == [1]
    assert e["precision"] == 0.5 and e["recall"] == 1.0
    e = evaluate_detections([], gts)
    assert e["tp"] == [] and e["fn"] == [0, 1] and e["recall"] == 0.0 and e["precision"] == 0.0
    e = evaluate_detections(dets, [])
    assert e["fp"] == [0, 1] and e["fn"] == []


def test_todo6_min_iou():
    gts = [_box(0, 0)]
    dets = [_box(0.5, 0, 4, 2, math.pi / 2)]  # close centre, crossing box
    assert len(evaluate_detections(dets, gts)["tp"]) == 1
    e = evaluate_detections(dets, gts, min_iou=0.5)
    assert e["tp"] == [] and e["fp"] == [0] and e["fn"] == [0]


# ----------------------------------------------------------------------------- TODO 7

def _fixture_cams():
    with open(FIXTURE, encoding="utf-8") as f:
        fx = json.load(f)
    calib = parse_calib(fx["calib"])
    axes = resolve_axes(fx["axes"])
    return fx, {name: make_camera(calib["cameras"][name], axes) for name in calib["cameras"]}


def test_todo7_projection_matches_fixture():
    fx, cams = _fixture_cams()
    for name, cam in cams.items():
        cases = [c for c in fx["cases"] if c["camera"] == name]
        uv, Z, ok = project_points(cam, np.array([c["point"] for c in cases]), clip=False)
        assert uv.shape == (len(cases), 2) and Z.shape == (len(cases),) and ok.dtype == bool
        for k, c in enumerate(cases):
            if c["uv"] is None:
                assert not ok[k] and np.isnan(uv[k]).all()
            else:
                assert ok[k]
                assert uv[k] == pytest.approx(c["uv"], abs=1e-6)
                assert Z[k] == pytest.approx(c["depth"], abs=1e-6)


def test_todo7_clip_and_behind():
    _, cams = _fixture_cams()
    cam = cams["cam01"]  # front camera, looks along +x of the vehicle
    pts = np.array([[10.0, 0, 0], [-10.0, 0, 0], [3.0, 4.0, 0.0]])  # ahead, behind, ahead but far left
    uv, Z, ok = project_points(cam, pts, clip=False)
    assert ok[0] and 0 <= uv[0, 0] < cam["width"] and 0 <= uv[0, 1] < cam["height"]
    assert not ok[1] and Z[1] < 0  # behind the camera: depth is still returned
    uv_c, _, ok_c = project_points(cam, pts, clip=True)
    for k in range(len(pts)):
        if ok_c[k]:
            assert ok[k] and 0 <= uv_c[k, 0] < cam["width"] and 0 <= uv_c[k, 1] < cam["height"]
        else:
            assert np.isnan(uv_c[k]).all()
    assert ok[2] and uv[2, 0] < 0  # projects (inside r_max) but left of the image ...
    assert not ok_c[2]  # ... so clip=True rejects it


# ----------------------------------------------------------------------------- TODO 8

def test_todo8_iou_2d_known_answers():
    assert iou_2d((0, 0, 10, 10), (5, 5, 15, 15)) == pytest.approx(25 / 175)  # 25 / (100 + 100 - 25) = 1/7
    assert iou_2d((0, 0, 10, 10), (0, 0, 10, 10)) == pytest.approx(1.0)
    assert iou_2d((0, 0, 10, 10), (20, 20, 30, 30)) == 0.0  # disjoint
    assert iou_2d((0, 0, 10, 10), (10, 0, 20, 10)) == 0.0  # touching edge: no area
    assert iou_2d((0, 0, 10, 10), (2, 2, 4, 4)) == pytest.approx(0.04)  # containment: 4 / 100
    assert iou_2d((0, 0, 10, 10), (5, 5, 5, 5)) == 0.0  # degenerate box
    a, b = (3, 4, 20, 18), (10, 1, 30, 12)
    assert iou_2d(a, b) == pytest.approx(iou_2d(b, a))  # symmetric
    assert 0.0 < iou_2d(a, b) < 1.0


# ----------------------------------------------------------------------------- end to end

def test_todos_end_to_end_recall_on_synthetic():
    tp = fn = 0
    for f in D.synthetic_frames(0, "easy", 6):
        r = run_pipeline(f["xyz"])
        vis, _ = visible_labels(f["xyz"], f["labels"], 10)
        e = evaluate_detections(r["detections"], vis)
        tp += len(e["tp"])
        fn += len(e["fn"])
    assert tp / (tp + fn) >= 0.8
    r = run_pipeline(D.synthetic_frames(0, "easy", 1)[0]["xyz"], cluster="dbscan")
    assert r["stages"][3]["count"] > 0 and len(r["detections"]) > 0
