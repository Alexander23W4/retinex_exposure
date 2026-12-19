"""Enhancement algorithms for normalized RGB float32 images."""

import math

import cv2
import numpy as np


EPSILON = 1e-6
MIN_RESPONSE_RANGE = 1e-5

"""
    整体提亮
    每个 RGB 通道都做幂变换。默认 \(\gamma=0.5\)，也就是开平方。归一化后，暗像素 0.04 会变成 0.20，亮像素 0.81 会变成 0.90
"""
def gamma(img, gamma=0.5):
    """Apply a power-law correction to all RGB channels."""
    if not math.isfinite(gamma) or gamma <= 0:
        raise ValueError("gamma must be finite and greater than zero.")
    return np.power(img, gamma, dtype=np.float32)

"""
    亮度基本够用，但局部纹理或文字看不清时，试 CLAHE  
    提升对比度
    提升细节, 但是也会放大噪声
"""
def clahe(img):
    """Equalize local contrast on the Lab lightness channel."""
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB)
    lightness = np.rint(lab[..., 0] * (255.0 / 100.0)).astype(np.uint8)
    equalizer = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    lab[..., 0] = equalizer.apply(lightness).astype(np.float32) * (100.0 / 255.0)

    rgb = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
    return np.clip(rgb, 0.0, 1.0)

"""
    SSR 先用高斯模糊估计每个位置的照明
    算出 log(原图亮度 / 模糊后亮度) 后，每个像素都有了一个响应值。
    接下来，SSR 把这些响应值拉伸到 [0,1]，拉伸后的值直接作为输出图像的像素值。
    减弱照明差异、让局部纹理更容易比较
    削弱了照明强弱的影响，让输出主要反映每个像素比周围亮多少或暗多少
"""
def ssr(img, sigma=30):
    """Enhance an image using a single Gaussian illumination scale."""
    log_image = np.log(img + EPSILON)
    response = _log_response(img, log_image, sigma)
    return _stretch_response(img, response)

"""
    MSR 会对这三个尺度(大中小)各算一次 log(原图亮度 / 模糊亮度)，把同一像素的三个响应取平均，然后对整张响应图做一次拉伸
"""
def msr(img, sigmas=(15, 80, 250)):
    """Average log responses across scales before visualizing the result."""
    sigmas = tuple(sigmas)
    if not sigmas:
        raise ValueError("MSR requires at least one sigma.")

    log_image = np.log(img + EPSILON)
    response = np.zeros_like(log_image)
    for sigma in sigmas:
        response += _log_response(img, log_image, sigma)
    response /= len(sigmas)
    return _stretch_response(img, response)


def _log_response(img, log_image, sigma):
    if not math.isfinite(sigma) or sigma <= 0:
        raise ValueError("sigma must be finite and greater than zero.")

    illumination = cv2.GaussianBlur(img, (0, 0), sigmaX=sigma)
    return log_image - np.log(illumination + EPSILON)


def _stretch_response(img, response):
    lower, upper = np.percentile(response, (1, 99)).astype(np.float32)
    span = upper - lower
    if span <= MIN_RESPONSE_RANGE:
        return img.copy()

    return np.clip((response - lower) / span, 0.0, 1.0)


def improved(img):
    """Enhance shared illumination and return the Retinex components."""
    initial = np.max(img, axis=2)
    guided = cv2.ximgproc.guidedFilter(initial, initial, radius=15, eps=0.001)
    illumination = np.clip(guided, 0.01, 1.0)
    reflectance = img / illumination[..., None]

    median = np.clip(np.median(illumination), 0.01, 0.99)
    exponent = np.clip(np.log(0.45) / np.log(median), 0.3, 1.0)
    brighter = np.minimum(illumination ** exponent, 6.0 * illumination)

    filtered = cv2.bilateralFilter(reflectance, 7, 0.1, 5)
    weight = ((1.0 - illumination) ** 2)[..., None]
    denoised = weight * filtered + (1.0 - weight) * reflectance
    detail = denoised - cv2.GaussianBlur(denoised, (0, 0), 1.5)
    enhanced_reflectance = np.maximum(
        denoised + 0.3 * illumination[..., None] * detail, 0.0
    )

    # Limit the shared illumination so all RGB channels remain in range.
    limit = 1.0 / np.maximum(np.max(enhanced_reflectance, axis=2), EPSILON)
    enhanced_illumination = np.minimum(brighter, limit).astype(np.float32)
    result = np.clip(enhanced_reflectance * enhanced_illumination[..., None], 0, 1)
    return result.astype(np.float32), {
        "illumination": illumination,
        "reflectance": reflectance,
        "illumination_enhanced": enhanced_illumination,
        "reflectance_enhanced": enhanced_reflectance,
    }
