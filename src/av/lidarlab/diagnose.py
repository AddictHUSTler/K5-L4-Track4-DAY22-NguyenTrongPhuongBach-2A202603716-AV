"""Which pipeline stage lost each missed object (FN) and where false positives (FP) come from.

Written for the Day 22 lab (report question 1). Uses the output of ``run_pipeline`` and
``evaluate_detections``; the rules are simple heuristics, documented below.
"""
from __future__ import annotations

import math

import numpy as np

from .perception import points_in_box

__all__ = ["FN_STAGES", "FP_KINDS", "diagnose_frame"]

FN_STAGES = ("ground", "cluster", "size_filter", "box_or_merge")
FP_KINDS = ("near_object", "clutter")


def diagnose_frame(xyz, result, evaluation, gts, all_labels=None, min_obj_points: int = 5, max_dist: float = 2.0):
    """Attribute every FN to a stage and every FP to a kind.

    FN rules (first that applies), using the points inside the label box (+0.1 m):
      * ``ground``: fewer than ``min_obj_points`` of them survive the ground/height filter;
      * ``cluster``: they survive but none belongs to a kept cluster (too sparse / too small);
      * ``size_filter``: their main cluster got a box, but the size filter removed it;
      * ``box_or_merge``: a detection exists for that cluster but its centre is more than
        ``max_dist`` away or it was matched to another object (merge, split or bad fit).
    FP rules: ``near_object`` if the detection centre is within ``2 * max_dist`` of any label
    (``all_labels``, including those with < 5 points), else ``clutter`` (poles, walls, ground
    left-overs).

    Returns:
        ``{"fn": {stage: count}, "fp": {kind: count}}``.
    """
    p = np.asarray(xyz, np.float32)
    obj = result["masks"]["object"]
    label = result["label"]
    det_clusters = {d["cluster"] for d in result["detections"]}
    raw_clusters = {d["cluster"] for d in result["raw_boxes"]}
    fn = {k: 0 for k in FN_STAGES}
    for j in evaluation["fn"]:
        inside = points_in_box(p, gts[j], margin=0.1)
        surv = inside & obj
        if int(surv.sum()) < min_obj_points:
            fn["ground"] += 1
            continue
        labs = label[surv]
        labs = labs[labs >= 0]
        if not len(labs):
            fn["cluster"] += 1
            continue
        main = int(np.bincount(labs).argmax())
        if main in raw_clusters and main not in det_clusters:
            fn["size_filter"] += 1
        else:
            fn["box_or_merge"] += 1
    fp = {k: 0 for k in FP_KINDS}
    ref = all_labels if all_labels is not None else gts
    for i in evaluation["fp"]:
        d = result["detections"][i]
        near = any(math.hypot(d["x"] - g["x"], d["y"] - g["y"]) <= 2 * max_dist for g in ref)
        fp["near_object" if near else "clutter"] += 1
    return {"fn": fn, "fp": fp}
