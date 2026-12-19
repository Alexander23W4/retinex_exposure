"""Render a consistent visual comparison of Retinex components."""

import cv2
import numpy as np


def render_decomposition(image, result, maps):
    """Return a labeled 2×3 RGB montage with shared component scales."""
    panels = (
        ("Input", image),
        ("Illumination", maps["illumination"]),
        ("Reflectance / 2", maps["reflectance"] / 2),
        ("Enhanced", result),
        ("Enhanced illumination", maps["illumination_enhanced"]),
        ("Enhanced reflectance / 2", maps["reflectance_enhanced"] / 2),
    )
    height, width = image.shape[:2]
    scale = min(640 / width, 480 / height, 1.0)
    size = (max(240, round(width * scale)), max(1, round(height * scale)))
    # Preserve aspect ratio inside the tile, including for small inputs.
    image_size = (max(1, round(width * scale)), size[1])
    tile_width, tile_height = size
    header = 30
    canvas = np.full((2 * (tile_height + header), 3 * tile_width, 3), 20, np.uint8)
    for index, (title, pixels) in enumerate(panels):
        row, col = divmod(index, 3)
        y, x = row * (tile_height + header), col * tile_width
        pixels = np.clip(pixels, 0, 1)
        if pixels.ndim == 2:
            pixels = cv2.cvtColor(pixels, cv2.COLOR_GRAY2RGB)
        pixels = cv2.resize(pixels, image_size, interpolation=cv2.INTER_AREA)
        left = x + (tile_width - image_size[0]) // 2
        canvas[y + header:y + header + tile_height, left:left + image_size[0]] = np.rint(pixels * 255).astype(np.uint8)
        cv2.putText(canvas, title, (x + 8, y + 21), cv2.FONT_HERSHEY_SIMPLEX,
                    0.48, (255, 255, 255), 1, cv2.LINE_AA)
    return canvas.astype(np.float32) / 255
