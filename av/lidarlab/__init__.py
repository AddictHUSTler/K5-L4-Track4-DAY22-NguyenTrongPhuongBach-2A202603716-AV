"""Day 22 LiDAR perception lab package.

Most modules are vendored from AI20K-AV-SIM (tác giả: anh Mậu Dũng, MIT licence; see NOTICE),
with eight TODOs (plus an optional bonus block) added for the lab. Frames: vehicle frame (x forward, y left, z up).
"""
from .data import SETTINGS, load_real, synthetic_frames, write_synthetic  # noqa: F401
from .ground import plane_z, ransac_ground, ransac_ground_js  # noqa: F401
from .hungarian import hungarian  # noqa: F401
from .once import box_to_vehicle, parse_bin, parse_calib, parse_labels, points_to_vehicle, resolve_axes  # noqa: F401
from .perception import (PIPELINE_DEFAULTS, cluster_grid, dbscan, evaluate_detections, fit_aabb, fit_lshape,  # noqa: F401
                         iou_bev, points_in_box, run_pipeline, visible_labels)
from .project import default_camera, make_camera, project_points  # noqa: F401
