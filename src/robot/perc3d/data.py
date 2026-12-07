"""LiDAR frames: a seeded synthetic KITTI-style scan (default, no download), KITTI and VinFast readers.

LiDAR frame everywhere: x forward, y left, z up, origin at the sensor (1.73 m above the road, as on
the KITTI car). Boxes are [x, y, z, length, width, height, yaw] with z at the box centre.
Real data is only read from paths given on the command line or in VF_ROOT / VF_LABELS; nothing is
copied into the repo.
"""
import json
from pathlib import Path

import numpy as np

SENSOR_HEIGHT = 1.73
RINGS = np.deg2rad(np.linspace(-24.8, 2.0, 64))   # HDL-64E-like elevation span
AZIMUTH_STEP_DEG = 0.4
MAX_RANGE = 80.0
WALL_Y = 18.0

# point labels of the synthetic frame
GROUND, CAR, PEDESTRIAN, POLE, WALL, LOW = range(6)
LABEL_NAMES = {GROUND: "ground", CAR: "car", PEDESTRIAN: "pedestrian", POLE: "pole", WALL: "wall",
               LOW: "low_obstacle"}


def ground_height(x, y, slope, curvature):
    """Road surface z (LiDAR frame): a gentle slope plus a bowl that rises away from the car."""
    return -SENSOR_HEIGHT + slope[0] * x + slope[1] * y + curvature * (x * x + y * y)


def _place(rng, placed, count, r_min, r_max, radius):
    """Random (x, y) in an annulus, rejecting overlaps with already placed objects and the wall."""
    out = []
    for _ in range(count * 50):
        if len(out) == count:
            break
        r, a = rng.uniform(r_min, r_max), rng.uniform(-np.pi, np.pi)
        x, y = r * np.cos(a), r * np.sin(a)
        if y > WALL_Y - 3 or any(np.hypot(x - px, y - py) < radius + pr + 0.5 for px, py, pr in placed):
            continue
        placed.append((x, y, radius))
        out.append((x, y))
    return out


def _hit_box(d, box):
    """Ray (from the origin, unit directions d) against a yawed box; distance or inf."""
    x, y, z, length, width, height, yaw = box
    c, s = np.cos(yaw), np.sin(yaw)
    rot = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    origin = rot.T @ -np.array([x, y, z])
    local = d @ rot
    half = np.array([length, width, height]) / 2
    with np.errstate(divide="ignore", invalid="ignore"):
        t1, t2 = (-half - origin) / local, (half - origin) / local
    t_near = np.nanmax(np.minimum(t1, t2), axis=1)
    t_far = np.nanmin(np.maximum(t1, t2), axis=1)
    hit = (t_far >= np.maximum(t_near, 0)) & (t_near > 0)
    return np.where(hit, t_near, np.inf)


def _hit_cylinder(d, x, y, radius, z0, z1):
    a = d[:, 0] ** 2 + d[:, 1] ** 2
    b = -2 * (d[:, 0] * x + d[:, 1] * y)
    c = x * x + y * y - radius * radius
    disc = b * b - 4 * a * c
    with np.errstate(invalid="ignore", divide="ignore"):
        t = (-b - np.sqrt(disc)) / (2 * a)
    z = t * d[:, 2]
    return np.where((disc >= 0) & (t > 0) & (z >= z0) & (z <= z1), t, np.inf)


def synthetic_frame(seed=0):
    """Deterministic KITTI-like scan: 64 rings ray-cast analytically against road, cars, pedestrians,
    unlabeled poles, low obstacles and a wall.

    Returns dict: points (N, 4) float32 [x, y, z, intensity], labels (N,) int (see LABEL_NAMES),
    boxes (list of 7 floats, cars and pedestrians only), classes (names), seed, slope, curvature.
    """
    rng = np.random.default_rng(seed)
    slope = rng.uniform(-0.01, 0.01, 2)
    curvature = rng.uniform(1.0e-4, 2.0e-4)
    placed, objects = [], []  # objects: (label, kind, params)
    boxes, classes = [], []
    for x, y in _place(rng, placed, int(rng.integers(3, 9)), 6, 34, 2.4):
        length, width, height = rng.uniform(3.9, 4.8), rng.uniform(1.6, 1.9), rng.uniform(1.4, 1.7)
        box = [x, y, ground_height(x, y, slope, curvature) + height / 2, length, width, height,
               rng.uniform(-np.pi, np.pi)]
        objects.append((CAR, "box", box))
        boxes.append(box)
        classes.append("Car")
    for x, y in _place(rng, placed, int(rng.integers(1, 5)), 5, 25, 0.4):
        size, height = rng.uniform(0.5, 0.7), rng.uniform(1.6, 1.85)
        box = [x, y, ground_height(x, y, slope, curvature) + height / 2, size, size, height,
               rng.uniform(-np.pi, np.pi)]
        objects.append((PEDESTRIAN, "box", box))
        boxes.append(box)
        classes.append("Pedestrian")
    for x, y in _place(rng, placed, int(rng.integers(2, 6)), 6, 35, 0.2):
        z0 = ground_height(x, y, slope, curvature)
        objects.append((POLE, "cylinder", (x, y, 0.12, z0, z0 + 4.0)))
    for x, y in _place(rng, placed, int(rng.integers(1, 4)), 5, 20, 0.5):
        height = rng.uniform(0.2, 0.35)
        objects.append((LOW, "box", [x, y, ground_height(x, y, slope, curvature) + height / 2,
                                     0.6, 0.6, height, rng.uniform(-np.pi, np.pi)]))

    azimuth = np.deg2rad(np.arange(-180, 180, AZIMUTH_STEP_DEG))
    el, az = np.meshgrid(RINGS + rng.normal(0, 0.0005, len(RINGS)), azimuth, indexing="ij")
    d = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], -1).reshape(-1, 3)

    # road: c h^2 t^2 + (a dx + b dy - dz) t - H = 0, smallest positive root
    qa = curvature * (d[:, 0] ** 2 + d[:, 1] ** 2)
    qb = slope[0] * d[:, 0] + slope[1] * d[:, 1] - d[:, 2]
    disc = qb * qb + 4 * qa * SENSOR_HEIGHT
    with np.errstate(invalid="ignore", divide="ignore"):
        t_road = np.where(qa > 1e-12, (-qb + np.sqrt(disc)) / (2 * qa), SENSOR_HEIGHT / -qb)
    best = np.where((disc >= 0) & (t_road > 0), t_road, np.inf)
    label = np.full(len(d), GROUND)
    with np.errstate(divide="ignore"):
        t_wall = np.where(d[:, 1] > 1e-6, WALL_Y / d[:, 1], np.inf)
    z_wall = t_wall * d[:, 2]
    t_wall = np.where((z_wall > -SENSOR_HEIGHT - 1) & (z_wall < 3.0), t_wall, np.inf)
    for lab, t in [(WALL, t_wall)] + [
            (lab, _hit_box(d, p) if kind == "box" else _hit_cylinder(d, *p)) for lab, kind, p in objects]:
        closer = t < best
        best[closer], label[closer] = t[closer], lab

    keep = np.isfinite(best) & (best < MAX_RANGE) & (rng.random(len(d)) > 0.08)  # 8 % dropout
    t, d, label = best[keep], d[keep], label[keep]
    t = t + rng.normal(0, 0.02, len(t))                   # range noise
    points = d * t[:, None]
    road = label == GROUND
    points[road, 2] += rng.normal(0, 0.03, road.sum())    # road roughness
    base = np.array([0.30, 0.55, 0.25, 0.45, 0.35, 0.40])[label]
    intensity = np.clip(base * np.exp(-t / 120) + rng.normal(0, 0.03, len(t)), 0, 1)
    return {"points": np.c_[points, intensity].astype(np.float32), "labels": label,
            "boxes": [[float(v) for v in b] for b in boxes], "classes": classes, "seed": seed,
            "slope": [float(v) for v in slope], "curvature": float(curvature)}


def points_in_box(points, box):
    """Boolean mask of points inside a yawed box."""
    x, y, z, length, width, height, yaw = box
    p = np.asarray(points, float)[:, :3] - [x, y, z]
    c, s = np.cos(yaw), np.sin(yaw)
    lx, ly = c * p[:, 0] + s * p[:, 1], -s * p[:, 0] + c * p[:, 1]
    return (np.abs(lx) <= length / 2) & (np.abs(ly) <= width / 2) & (np.abs(p[:, 2]) <= height / 2)


def write_kitti(frame, directory):
    """Write velodyne/<id>.bin (float32 x y z intensity) and labels/<id>.json for a synthetic frame."""
    directory = Path(directory)
    stem = f"{frame['seed']:06d}"
    (directory / "velodyne").mkdir(parents=True, exist_ok=True)
    (directory / "labels").mkdir(parents=True, exist_ok=True)
    frame["points"].astype("<f4").tofile(directory / "velodyne" / f"{stem}.bin")
    (directory / "labels" / f"{stem}.json").write_text(
        json.dumps({"boxes": frame["boxes"], "classes": frame["classes"]}) + "\n")
    return directory / "velodyne" / f"{stem}.bin"


def read_kitti_bin(path):
    """(N, 4) float64 x, y, z, intensity from a KITTI/ONCE .bin file."""
    return np.fromfile(path, dtype="<f4").reshape(-1, 4).astype(np.float64)


def read_kitti_calib(path):
    values = {}
    for line in Path(path).read_text().splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            values[key.strip()] = np.array(value.split(), dtype=float)
    rect = values.get("R0_rect", np.eye(3).ravel()).reshape(3, 3)
    tr = values.get("Tr_velo_to_cam", values.get("Tr"))
    if tr is None:
        raise ValueError(f"{path}: calibration needs Tr_velo_to_cam")
    return rect, tr.reshape(3, 4)


def read_kitti_labels(label_path, calib_path):
    """KITTI object label_2 boxes converted to the LiDAR frame; DontCare is dropped.

    KITTI gives the bottom centre (x, y, z) in the rectified camera frame and yaw ry around the
    camera y axis: centre_rect = (x, y - h / 2, z), centre_velo = inv(Tr) inv(R0) centre_rect,
    yaw_velo = -ry - pi / 2.
    """
    rect, tr = read_kitti_calib(calib_path)
    velo_to_cam = np.eye(4)
    velo_to_cam[:3] = tr
    cam_to_velo = np.linalg.inv(velo_to_cam)
    boxes, classes = [], []
    for line in Path(label_path).read_text().splitlines():
        f = line.split()
        if not f or f[0] == "DontCare":
            continue
        h, w, length = map(float, f[8:11])
        x, y, z, ry = map(float, f[11:15])
        ref = np.linalg.solve(rect, [x, y - h / 2, z])
        cx, cy, cz = cam_to_velo[:3, :3] @ ref + cam_to_velo[:3, 3]
        yaw = (-ry - np.pi / 2 + np.pi) % (2 * np.pi) - np.pi
        boxes.append([float(cx), float(cy), float(cz), length, w, h, float(yaw)])
        classes.append(f[0])
    return boxes, classes


def kitti_frames(root, count):
    """First `count` frame ids of a KITTI object split folder with velodyne/, label_2/, calib/."""
    root = Path(root)
    stems = sorted(p.stem for p in (root / "velodyne").glob("*.bin"))[:count]
    if not stems:
        raise FileNotFoundError(f"No velodyne/*.bin under {root}")
    return stems


def read_kitti(root, stem):
    root = Path(root)
    boxes, classes = read_kitti_labels(root / "label_2" / f"{stem}.txt", root / "calib" / f"{stem}.txt")
    return {"points": read_kitti_bin(root / "velodyne" / f"{stem}.bin"), "boxes": boxes,
            "classes": classes, "frame": stem}


# VinFast (ONCE-style) layout, same reader logic as track4-sim-resources labs/car_data/vinfast.py.
# Class ids are inferred from box sizes there, not an official legend.
VF_CLASSES = {1: "Car", 2: "Truck", 3: "Bus", 4: "Cyclist", 5: "Pedestrian"}


def read_vinfast_labels(path):
    """Boxes [x, y, z, l, w, h, yaw] (LiDAR frame, box centre) and class names from one label file."""
    boxes, names = [], []
    for number, line in enumerate(Path(path).read_text().splitlines(), 1):
        fields = line.split()
        if not fields:
            continue
        if len(fields) != 8:
            raise ValueError(f"{path}:{number}: expected 8 fields, got {len(fields)}")
        values = [float(v) for v in fields]
        if not np.isfinite(values).all():
            raise ValueError(f"{path}:{number}: non-finite value")
        boxes.append(values[:7])
        names.append(VF_CLASSES.get(int(values[7]), f"class_{int(values[7])}"))
    return boxes, names


def vinfast_frames(root, sequence):
    frames = sorted((Path(root) / sequence / "lidar").glob("*.bin"))
    if not frames:
        raise FileNotFoundError(f"No lidar/*.bin in {sequence} under the given VinFast root")
    return frames


def read_vinfast(root, labels_root, sequence, frame_index):
    """One VinFast frame: <root>/<sequence>/lidar/<ts>.bin and <labels_root>/<sequence>/<ts>.txt.

    Returns dict points (N, 4), boxes, classes, frame (timestamp string). Labels are in the LiDAR
    frame like the points, so BEV IoU needs no axis change.
    """
    path = vinfast_frames(root, sequence)[frame_index]
    label = Path(labels_root) / sequence / f"{path.stem}.txt"
    boxes, classes = read_vinfast_labels(label) if label.is_file() else ([], [])
    return {"points": read_kitti_bin(path), "boxes": boxes, "classes": classes, "frame": path.stem,
            "has_labels": label.is_file()}
