# TUM RGB-D sample (8 frames)

8 RGB/depth pairs from `rgbd_dataset_freiburg1_xyz`, TUM RGB-D benchmark, licensed CC BY 4.0.
Source: https://cvg.cit.tum.de/data/datasets/rgbd-dataset

Cite: J. Sturm, N. Engelhard, F. Endres, W. Burgard, D. Cremers. "A Benchmark for the Evaluation
of RGB-D SLAM Systems". IROS 2012.

Changes: frames subsampled (every ~100th associated pair, |t_rgb - t_depth| < 0.02 s); files are
otherwise unmodified. `manifest.csv` lists the pairs.
