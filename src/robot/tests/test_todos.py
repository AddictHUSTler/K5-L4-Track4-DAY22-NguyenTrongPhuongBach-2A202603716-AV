"""Kiểm tra TODO 1-9 và phần code có sẵn.
Chạy: python tests/test_todos.py   (hoặc python -m pytest -q)"""
import math
import os
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from perc3d import camera, data, lidar, metrics, stereo, tum  # noqa: E402

K = camera.intrinsics(8, 6, 60.0)


def _render():
    return camera.render(camera.indoor_scene(0), 80, 60)


# ------------------------------------------------------------ provided code (must pass before any TODO)

def test_provided_intrinsics_and_render():
    k = camera.intrinsics(160, 120, 60.0)
    assert np.isclose(k[0, 0], 60 / math.tan(math.radians(30))) and np.isclose(k[0, 2], 79.5)
    rgb, depth = _render()
    assert rgb.shape == (60, 80, 3) and rgb.dtype == np.uint8 and depth.shape == (60, 80)
    finite = depth[np.isfinite(depth)]
    assert 0.2 < np.isfinite(depth).mean() < 1 and 1.0 < finite.min() and finite.max() < 25
    assert np.array_equal(_render()[1], depth, equal_nan=True), "render must be deterministic"


def test_provided_dbscan():
    rng = np.random.default_rng(0)
    a = rng.normal([0, 0, 0], 0.05, (30, 3))
    b = rng.normal([5, 0, 0], 0.05, (30, 3))
    labels = lidar.dbscan(np.r_[a, b, [[20, 20, 20]]], eps=0.5, min_points=5)
    assert set(labels[:30]) == {0} and set(labels[30:60]) == {1} and labels[60] == -1


def test_provided_bev_iou_and_match():
    box = [0, 0, 0, 4, 2, 1.5, 0]
    assert np.isclose(lidar.bev_iou(box, box), 1)
    assert np.isclose(lidar.bev_iou(box, [2, 0, 0, 4, 2, 1.5, 0]), 1 / 3)
    assert np.isclose(lidar.bev_iou([0, 0, 0, 2, 2, 1, 0], [0, 0, 0, 2, 2, 1, np.pi / 2]), 1)
    assert lidar.bev_iou(box, [10, 0, 0, 4, 2, 1.5, 0]) == 0
    assert lidar.match([[0.9, 0.8], [0.85, 0.1]], 0.5) == [(0, 1), (1, 0)]
    assert lidar.match(np.zeros((0, 3)), 0.5) == []


def test_provided_synthetic_frame():
    a, b = data.synthetic_frame(3), data.synthetic_frame(3)
    assert np.array_equal(a["points"], b["points"]) and a["boxes"] == b["boxes"]
    assert a["points"].shape[1] == 4 and len(a["points"]) > 20000
    assert {data.GROUND, data.CAR, data.WALL} <= set(np.unique(a["labels"]))
    assert 4 <= len(a["boxes"]) <= 12 and len(a["boxes"]) == len(a["classes"])
    car = a["boxes"][a["classes"].index("Car")]
    assert data.points_in_box(a["points"], car).sum() > 0
    with tempfile.TemporaryDirectory() as folder:
        path = data.write_kitti(a, folder)
        assert np.allclose(data.read_kitti_bin(path), a["points"])


def test_provided_kitti_and_vinfast_readers():
    with tempfile.TemporaryDirectory() as folder:
        calib, label = Path(folder) / "calib.txt", Path(folder) / "label.txt"
        # camera x right, y down, z forward = LiDAR -y, -z, x (no offset)
        calib.write_text("R0_rect: 1 0 0 0 1 0 0 0 1\nTr_velo_to_cam: 0 -1 0 0 0 0 -1 0 1 0 0 0\n")
        label.write_text("Car 0 0 0 0 0 0 0 1.5 1.8 4.2 2 1.73 10 0\nDontCare -1 -1 -10 0 0 0 0 -1 -1 -1 -1000 -1000 -1000 -10\n")
        boxes, classes = data.read_kitti_labels(label, calib)
        assert classes == ["Car"]
        assert np.allclose(boxes[0], [10, -2, -1.73 + 0.75, 4.2, 1.8, 1.5, -np.pi / 2])
        vf = Path(folder) / "000.txt"
        vf.write_text("1 2 -1 4.4 1.8 1.6 0.3 1\n5 -2 -1 0.8 0.8 1.7 0 5\n")
        boxes, names = data.read_vinfast_labels(vf)
        assert names == ["Car", "Pedestrian"] and boxes[0] == [1, 2, -1, 4.4, 1.8, 1.6, 0.3]


# ------------------------------------------------------------ TODO 1-2: camera geometry

def test_todo1_backproject():
    depth = np.full((6, 8), np.nan)
    depth[0, 0], depth[2, 5], depth[4, 1] = 2.0, 4.0, 0.0
    points = camera.backproject(depth, K)
    assert points.shape == (2, 3), "bỏ qua pixel NaN và pixel <= 0"
    f, cx, cy = K[0, 0], K[0, 2], K[1, 2]
    assert np.allclose(points[0], [(0 - cx) * 2 / f, (0 - cy) * 2 / f, 2]), "x = (u - cx) z / fx, y = (v - cy) z / fy"
    assert np.allclose(points[1], [(5 - cx) * 4 / f, (2 - cy) * 4 / f, 4]), "thứ tự điểm theo hàng (row-major)"


def test_todo2_project_points_zbuffer():
    f, cx, cy = K[0, 0], K[0, 2], K[1, 2]
    pixel = [(3 - cx) / f, (2 - cy) / f, 1]
    points = np.array([np.multiply(pixel, 5), np.multiply(pixel, 3), [0, 0, -2], [100, 0, 1]])
    sparse = camera.project_points(points, K, (6, 8))
    assert sparse.shape == (6, 8)
    assert np.isclose(sparse[2, 3], 3), "z-buffer: hai điểm cùng pixel thì giữ điểm gần nhất"
    assert np.count_nonzero(sparse) == 1, "bỏ điểm z <= 0 và điểm rơi ngoài ảnh; pixel trống = 0"


def test_todo1_todo2_roundtrip_on_render():
    _, depth = _render()
    k = camera.intrinsics(80, 60)
    again = camera.project_points(camera.backproject(depth, k), k, depth.shape)
    valid = np.isfinite(depth)
    assert np.allclose(again[valid], depth[valid], atol=1e-6), "backproject rồi project phải ra lại depth"
    assert np.all(again[~valid] == 0)


# ------------------------------------------------------------ TODO 3-4: depth metrics

def test_todo3_depth_metrics():
    rng = np.random.default_rng(0)
    gt = rng.uniform(1, 10, (20, 30))
    gt[0, :5] = np.nan
    gt[1, :5] = 0
    gt[2, :5] = 100                      # beyond max_depth: not scored
    good = np.ones(gt.shape, bool)
    good[:3, :5] = False
    perfect = metrics.depth_metrics(gt * 0.5, gt)
    assert perfect["pixels"] == 600 - 15, "chỉ chấm pixel GT hữu hạn và nằm trong (min_depth, max_depth)"
    assert np.isclose(perfect["scale"], 2) and perfect["abs_rel"] < 1e-12 and perfect["delta1"] == 1
    raw = metrics.depth_metrics(gt * 0.5, gt, median_scaling=False)
    assert np.isclose(raw["abs_rel"], 0.5) and raw["scale"] == 1 and raw["delta1"] == 0
    assert np.isclose(raw["rmse"], np.sqrt(np.mean((0.5 * gt[good]) ** 2)))
    sq = metrics.depth_metrics(gt + 1, gt, median_scaling=False)
    assert np.isclose(sq["sq_rel"], np.mean(1 / gt[good])), "sq_rel = mean((p - g)^2 / g)"
    huge = metrics.depth_metrics(np.full_like(gt, 1e6), gt, median_scaling=False)
    assert huge["rmse"] < 80, "clip dự đoán về [min_depth, max_depth] sau khi scale"
    for bad in (np.ones((2, 2)),):
        try:
            metrics.depth_metrics(bad, gt)
        except ValueError:
            pass
        else:
            raise AssertionError("shape khác nhau phải báo ValueError")


def test_todo4_fit_scale_shift():
    rng = np.random.default_rng(1)
    gt = rng.uniform(1, 10, (20, 30))
    aligned, s, t = metrics.fit_scale_shift(0.25 * gt - 0.4, gt, "depth")
    assert np.isclose(s, 4) and np.isclose(t, 1.6) and np.allclose(aligned, gt)
    disparity = 3 / gt + 0.2
    aligned, s, t = metrics.fit_scale_shift(disparity, gt, "disparity")
    assert np.isclose(s, 1 / 3) and np.isclose(t, -0.2 / 3), "disparity: s * pred + t ≈ 1 / gt"
    assert np.allclose(aligned, gt), "trả về DEPTH đã căn chỉnh = 1 / (s * pred + t)"
    _, s, t = metrics.fit_scale_shift(np.full_like(gt, 2.0), gt, "depth")
    assert s == 1 and np.isclose(t, gt.mean() - 2), "pred hằng: s = 1, t = mean(target - pred)"
    rows = metrics.evaluate_all(disparity, gt, "disparity")
    assert rows["lsq_disparity"]["abs_rel"] < 1e-9 < rows["median"]["abs_rel"]


# ------------------------------------------------------------ TODO 5-7: LiDAR

def _plane_cloud(seed=0):
    rng = np.random.default_rng(seed)
    xy = rng.uniform(-20, 20, (2000, 2))
    ground = np.c_[xy, -1.7 + 0.02 * xy[:, 0] + rng.normal(0, 0.02, 2000)]
    box = rng.uniform([4, 4, -1.4], [6, 6, 0.0], (300, 3))
    wall = np.c_[rng.uniform(-20, 20, 800), np.full(800, 15.0), rng.uniform(-1.0, 2, 800)]
    return np.r_[ground, box, wall]


def test_todo5_ground_plane():
    points = _plane_cloud()
    plane, mask = lidar.ground_plane(points, seed=0, threshold=0.1)
    plane = np.asarray(plane)
    assert plane.shape == (4,) and np.isclose(np.linalg.norm(plane[:3]), 1) and plane[2] > 0
    expected = np.array([-0.02, 0, 1, 1.7]) / np.linalg.norm([-0.02, 0, 1])
    assert np.allclose(plane, expected, atol=0.01), "sau SVD refit mặt phẳng phải sát mặt đường thật"
    assert mask[:2000].mean() > 0.99 and mask[2000:2300].mean() < 0.1
    assert not mask[2300:].any(), "tường đứng phải bị loại bởi max_tilt"
    again = lidar.ground_plane(points, seed=0, threshold=0.1)
    assert np.array_equal(again[1], mask), "cùng seed phải cho cùng kết quả"
    for bad in (points[:2], np.c_[points[:, :2]]):
        try:
            lidar.ground_plane(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("< 3 điểm hoặc không đủ cột XYZ phải báo ValueError")
    try:
        lidar.ground_plane(points[2300:], max_tilt=0.1)   # only the wall: no valid horizontal plane
    except ValueError:
        pass
    else:
        raise AssertionError("không có mặt phẳng hợp lệ phải báo ValueError")


def test_todo6_cluster_boxes():
    points = np.array([[0, 0, 0], [2, 1, 1], [10, 10, 0], [11, 12, 2], [50, 50, 50.0]])
    boxes = lidar.cluster_boxes(points, np.array([1, 1, 0, 0, -1]))
    assert len(boxes) == 2, "mỗi cụm một box, bỏ nhãn -1"
    assert np.allclose(boxes[0], [10.5, 11, 1, 1, 2, 2, 0]), "box theo thứ tự nhãn tăng dần"
    assert np.allclose(boxes[1], [1, 0.5, 0.5, 2, 1, 1, 0])
    assert lidar.cluster_boxes(points, np.full(5, -1)) == []


def test_todo7_evaluate_boxes():
    truth = [[0, 0, 0, 4, 2, 1.5, 0], [10, 0, 0, 4, 2, 1.5, 0]]
    pred = [[10.2, 0, 0, 4, 2, 1.5, 0], [0, 0, 0, 4, 2, 1.5, 0], [30, 0, 0, 1, 1, 1, 0]]
    r = lidar.evaluate_boxes(pred, truth, 0.5)
    assert (r["tp"], r["fp"], r["fn"]) == (2, 1, 0)
    assert np.isclose(r["precision"], 2 / 3) and r["recall"] == 1
    assert np.isclose(r["mean_iou"], (1 + 3.8 / 4.2) / 2)
    shifted = lidar.evaluate_boxes([[2, 0, 0, 4, 2, 1.5, 0]], truth[:1], 0.5)
    assert shifted["tp"] == 0 and shifted["fn"] == 1, "IoU 1/3 < 0.5 không được tính là khớp"
    empty = lidar.evaluate_boxes([], truth, 0.5)
    assert (empty["tp"], empty["fn"], empty["precision"], empty["recall"]) == (0, 2, 0.0, 0.0)
    none = lidar.evaluate_boxes(pred, [], 0.5)
    assert none["fp"] == 3 and none["recall"] == 0.0



def test_provided_stereo_render_and_texture():
    scene = camera.indoor_scene(0)
    left, depth = camera.render(scene, 80, 60)
    right, depth_r = camera.render(scene, 80, 60, baseline=0.12)
    assert not np.array_equal(left, right), "camera phải dịch sang phải theo baseline"
    textured, depth_t = camera.render(scene, 80, 60, texture=True)
    assert np.array_equal(depth, depth_t, equal_nan=True), "texture không được đổi depth"
    assert not np.array_equal(left, textured)


def test_provided_tum_sample():
    entries = tum.frames()
    assert len(entries) >= 4, "thiếu robot/tum_sample"
    rgb, depth = tum.load(entries[0])
    assert rgb.shape[:2] == depth.shape == (240, 320)
    finite = depth[np.isfinite(depth)]
    assert 0.5 < np.isfinite(depth).mean() and 0.3 < finite.min() and finite.max() < 10
    sparse = tum.sample_sparse(depth, 0.05, seed=0)
    assert abs(np.isfinite(sparse).sum() / np.isfinite(depth).sum() - 0.05) < 0.005
    assert np.isfinite(tum.interpolate(sparse, "nearest")).all()


def test_todo8_xyz_error():
    k = camera.intrinsics(9, 9, 60.0)            # odd size: pixel (4, 4) is the principal point
    gt = np.full((9, 9), 2.0)
    gt[0, 0] = np.nan
    pred = gt.copy()
    pred[4, 4] = 2.2                               # 10 % depth error on the optical axis -> 0.2 m
    r = metrics.xyz_error(pred, gt, k)
    assert r["pixels"] == 80
    assert np.isclose(r["xyz_median_m"], 0.0) and r["xyz_p95_m"] < 0.2 + 1e-9
    off = gt.copy()
    off[8, 8] = 3.0                                # off-axis 1 m depth error: 3D error = 1 m x ray length
    ray = math.sqrt(((8 - 4) / k[0, 0]) ** 2 + ((8 - 4) / k[1, 1]) ** 2 + 1)
    r_off = metrics.xyz_error(off, gt, k)
    assert np.isclose(r_off["xyz_p95_m"], np.percentile(np.r_[np.zeros(79), ray], 95)), \
        "sai số phải nhân với độ dài tia ‖((u-cx)/fx, (v-cy)/fy, 1)‖"
    pred_nan = pred.copy()
    pred_nan[1, 1] = np.nan                        # missing prediction is skipped, not counted as 0
    assert metrics.xyz_error(pred_nan, gt, k)["pixels"] == 79
    for bad in ((pred[:3], gt), (np.full((9, 9), np.nan), gt)):
        try:
            metrics.xyz_error(*bad, k)
        except ValueError:
            pass
        else:
            raise AssertionError("phải báo ValueError khi sai kích thước hoặc không còn pixel hợp lệ")


def test_todo9_disparity_to_depth():
    d = np.array([[10.0, 20.0], [0.0, np.nan]])
    z = stereo.disparity_to_depth(d, 200.0, 0.1)
    assert np.allclose(z[0], [2.0, 1.0]) and np.isnan(z[1]).all()
    assert np.isnan(stereo.disparity_to_depth(np.array([-1.0]), 200.0, 0.1)).all()
    scene = camera.indoor_scene(0)
    left, depth = camera.render(scene, 160, 120, texture=True)
    right, _ = camera.render(scene, 160, 120, baseline=stereo.BASELINE, texture=True)
    k = camera.intrinsics(160, 120)
    z = stereo.disparity_to_depth(stereo.sgbm(left, right, 32, 5), k[0, 0])
    ok = np.isfinite(z) & np.isfinite(depth)
    assert ok.mean() > 0.5 and np.median(np.abs(z[ok] - depth[ok]) / depth[ok]) < 0.1


if __name__ == "__main__":
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as exc:  # noqa: BLE001 - report every failure
                failed += 1
                print(f"FAIL {name}: {type(exc).__name__}: {exc}")
    print(f"{failed} test lỗi" if failed else "tất cả test PASS")
    sys.exit(1 if failed else 0)
