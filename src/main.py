"""Read an image, run an enhancement algorithm, and save its result."""

import argparse
import math
from pathlib import Path

import cv2
import numpy as np

from . import algorithms
from .parameters import load_parameters


def load_image(path: Path) -> np.ndarray:
    """Decode an 8-bit or 16-bit image as normalized RGB float32."""
    encoded = np.frombuffer(path.read_bytes(), dtype=np.uint8)
    if encoded.size == 0:
        raise ValueError(f"Image file is empty: {path}")

    bgr = cv2.imdecode(encoded, cv2.IMREAD_COLOR | cv2.IMREAD_ANYDEPTH)
    if bgr is None:
        raise ValueError(f"Could not decode image: {path}")
    if bgr.dtype not in (np.uint8, np.uint16):
        raise ValueError(f"Expected an 8-bit or 16-bit image: {path}")

    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    return rgb.astype(np.float32) / np.float32(np.iinfo(rgb.dtype).max)


def save_image(path: Path, image: np.ndarray) -> None:
    """Save a finite RGB float32 array as an 8-bit PNG."""
    if image.ndim != 3 or image.shape[2] != 3 or image.dtype != np.float32:
        raise ValueError("Expected an H×W×3 RGB float32 image.")
    if not np.isfinite(image).all():
        raise ValueError("Algorithm output contains NaN or infinity.")

    rgb = np.rint(np.clip(image, 0.0, 1.0) * 255).astype(np.uint8)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    success, encoded = cv2.imencode(".png", bgr)
    if not success:
        raise ValueError(f"Could not encode output image: {path}")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encoded.tobytes())


def positive_float(value: str) -> float:
    try:
        number = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError("expected a finite number greater than zero") from None
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("expected a finite number greater than zero")
    return number


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="input image file")
    parser.add_argument(
        "--algorithm", choices=("gamma", "clahe", "ssr", "msr", "improved"), required=True
    )
    parser.add_argument("--output", type=Path, required=True, help="output directory")
    parser.add_argument("--config", type=Path, help="Algorithm parameter JSON")
    parser.add_argument("--gamma", type=positive_float, help="Override the Gamma exponent")
    parser.add_argument("--sigma", type=positive_float, help="Override the SSR Gaussian sigma")
    args = parser.parse_args(argv)

    try:
        parameters = load_parameters(args.config)
        image = load_image(args.input)
        if args.algorithm == "gamma":
            result = algorithms.gamma(image, gamma=args.gamma if args.gamma is not None else parameters.gamma)
        elif args.algorithm == "clahe":
            result = algorithms.clahe(image, parameters.clahe_clip_limit, parameters.clahe_tile_grid_size)
        elif args.algorithm == "ssr":
            result = algorithms.ssr(image, sigma=args.sigma if args.sigma is not None else parameters.ssr_sigma)
        elif args.algorithm == "msr":
            result = algorithms.msr(image, parameters.msr_sigmas)
        else:
            result, maps = algorithms.improved(image, parameters.improved)

        if not isinstance(result, np.ndarray) or result.shape != image.shape:
            raise ValueError("Algorithm output must match the input image shape.")
        output_path = args.output / "result.png"
        save_image(output_path, result)
        if args.algorithm == "improved":
            from .visualize import render_decomposition

            comparison = render_decomposition(image, result, maps)
            save_image(args.output / "decomposition.png", comparison)
    except (OSError, ValueError, NotImplementedError, cv2.error) as error:
        parser.exit(1, f"error: {error}\n")

    print(f"Saved {output_path}")


if __name__ == "__main__":
    main()
