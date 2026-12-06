"""Depth predictors for the MuJoCo render: two offline simulated predictors, .npy files, and
an optional Hugging Face model (downloads only when the user asks with --predictor hf)."""
import numpy as np

DEFAULT_HF_MODEL = "depth-anything/Depth-Anything-V2-Small-hf"
FAR_FILL = 20.0  # metres used where the render has no depth (sky); never scored


def noisy(gt, seed=0, scale=0.8, noise=0.05):
    """Metric-like depth with an unknown global scale and 5 % per-pixel noise (returns depth)."""
    rng = np.random.default_rng(seed)
    g = np.where(np.isfinite(gt), gt, FAR_FILL)
    return np.maximum(scale * g * (1 + rng.normal(0, noise, g.shape)), 1e-3)


def relative(gt, seed=0, a=3.0, b=0.2, noise=0.05):
    """Affine-invariant inverse depth a / depth + b with 5 % depth noise (returns disparity),
    the output convention of relative models such as Depth Anything V2 relative."""
    rng = np.random.default_rng(seed + 1000)
    g = np.where(np.isfinite(gt), gt, FAR_FILL)
    return a / np.maximum(g * (1 + rng.normal(0, noise, g.shape)), 1e-3) + b


def from_file(path, shape):
    pred = np.load(path).astype(float)
    if pred.shape != tuple(shape):
        raise ValueError(f"{path}: shape {pred.shape} differs from the render {tuple(shape)}")
    return pred


def huggingface(rgb, model_id=DEFAULT_HF_MODEL):
    """Run any transformers depth-estimation model on CPU; returns the raw output resized to the image.

    Relative checkpoints return inverse depth (score with kind='disparity'); metric checkpoints
    return metres (kind='depth'). Weights download from the Hugging Face Hub on first use.
    """
    try:
        import torch
        from PIL import Image
        from transformers import pipeline
    except ImportError as exc:
        raise RuntimeError("--predictor hf is optional: pip install torch transformers pillow") from exc
    estimator = pipeline("depth-estimation", model=model_id, device=-1)
    with torch.inference_mode():
        out = estimator(Image.fromarray(rgb))["predicted_depth"]
    out = torch.as_tensor(out, dtype=torch.float32).reshape(1, 1, *out.shape[-2:])
    resized = torch.nn.functional.interpolate(out, size=rgb.shape[:2], mode="bilinear", align_corners=False)
    return resized[0, 0].numpy().astype(float)
