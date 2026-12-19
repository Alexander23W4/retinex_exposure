"""Image quality metrics for aligned, normalized RGB pairs."""

import numpy as np
from skimage.metrics import peak_signal_noise_ratio, structural_similarity


def brightness(image):
    return image @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def mean_saturation(image):
    maximum = image.max(axis=2)
    chroma = maximum - image.min(axis=2)
    saturation = np.divide(chroma, maximum, out=np.zeros_like(chroma), where=maximum > 0)
    return float(saturation.mean())


def image_metrics(result, reference):
    if result.shape != reference.shape or result.ndim != 3 or result.shape[2] != 3:
        raise ValueError("Result and reference must have the same H×W×3 shape")
    if not np.isfinite(result).all() or not np.isfinite(reference).all():
        raise ValueError("Images contain non-finite values")
    if result.min() < 0 or result.max() > 1 or reference.min() < 0 or reference.max() > 1:
        raise ValueError("Images must be in [0, 1]")
    window = min(7, result.shape[0], result.shape[1])
    if window % 2 == 0:
        window -= 1
    if window < 3:
        raise ValueError("Images must be at least 3×3 for SSIM")
    psnr = float("inf") if np.array_equal(result, reference) else float(
        peak_signal_noise_ratio(reference, result, data_range=1.0)
    )
    ssim = float(structural_similarity(reference, result, data_range=1.0,
                                       channel_axis=-1, win_size=window))
    return {
        "psnr": psnr,
        "ssim": ssim,
        "mean_brightness": float(brightness(result).mean()),
        "mean_saturation": mean_saturation(result),
        "saturation_ratio": float(np.any(result >= 0.98, axis=2).mean()),
    }
