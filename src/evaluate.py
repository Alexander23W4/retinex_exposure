"""Compare enhancement methods, run controlled ablations, or tune on development pairs."""

import argparse
import csv
import json
import platform
import sys
import time
from dataclasses import asdict, replace
from pathlib import Path

import cv2
import numpy as np
import skimage

from . import algorithms
from .algorithms import ImprovedConfig
from .main import load_image, positive_float, save_image
from .metrics import brightness, image_metrics
from .testbench import comparison_image, nonnegative_int, preview

METRICS = ("psnr", "ssim", "mean_brightness", "mean_saturation", "saturation_ratio", "ms")
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}


def paired_files(low_dir, high_dir, limit=0):
    def files(directory):
        if not directory.is_dir():
            raise ValueError(f"Missing image directory: {directory}")
        result = {p.name: p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES}
        if len({name.casefold() for name in result}) != len(result):
            raise ValueError(f"Duplicate filenames ignoring case in {directory}")
        return result

    low, high = files(low_dir), files(high_dir)
    if not low or low.keys() != high.keys():
        missing_high = sorted(low.keys() - high.keys())[:3]
        missing_low = sorted(high.keys() - low.keys())[:3]
        raise ValueError(f"Empty or unmatched pairs. Missing high: {missing_high}; missing low: {missing_low}")
    names = sorted(low, key=str.casefold)
    if limit:
        names = names[:limit]
    return [(low[name], high[name]) for name in names]


def load_config(path):
    if path is None:
        return ImprovedConfig()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Configuration must be a JSON object")
    try:
        return ImprovedConfig(**data)
    except TypeError as error:
        raise ValueError(f"Invalid configuration: {error}") from error


def tuning_candidates(base):
    if not (base.adaptive_gamma and base.denoise and base.sharpen and base.sharpen_strength > 0):
        raise ValueError("Tuning requires adaptive gamma, denoising and sharpening enabled")
    candidates = {"improved": base}
    grid = {
        "target": (0.35, 0.45, 0.55),
        "max_gain": (4.0, 6.0, 8.0),
        "denoise_sigma_color": (0.05, 0.1, 0.2),
        "sharpen_strength": (0.1, 0.3, 0.6),
    }
    for field, values in grid.items():
        for value in values:
            if value != getattr(base, field):
                name = f"{field}_{str(value).replace('.', 'p')}"
                candidates[name] = replace(base, **{field: value})
    return candidates


def build_methods(mode, config, gamma, sigma):
    if mode == "compare":
        methods = {
            "input": lambda image: image,
            "gamma": lambda image: algorithms.gamma(image, gamma),
            "clahe": algorithms.clahe,
            "ssr": lambda image: algorithms.ssr(image, sigma),
            "msr": algorithms.msr,
            "improved": lambda image: algorithms.improved(image, config)[0],
        }
        return methods, {"improved": config}
    if mode == "ablation":
        if not (config.illumination_method == "guided" and config.adaptive_gamma
                and config.denoise and config.sharpen and config.sharpen_strength > 0):
            raise ValueError("Ablation requires the full guided, adaptive, denoised and sharpened configuration")
        configs = {
            "improved": config,
            "gaussian_light": replace(config, illumination_method="gaussian"),
            "fixed_gamma": replace(config, adaptive_gamma=False),
            "no_denoise": replace(config, denoise=False),
            "no_sharpen": replace(config, sharpen=False),
        }
        methods = {"input": lambda image: image}
        methods.update({name: (lambda image, cfg=cfg: algorithms.improved(image, cfg)[0])
                        for name, cfg in configs.items()})
        return methods, configs
    if mode == "tune":
        configs = tuning_candidates(config)
        return {name: (lambda image, cfg=cfg: algorithms.improved(image, cfg)[0])
                for name, cfg in configs.items()}, configs
    raise ValueError(f"Unknown evaluation mode: {mode}")


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_histogram(path, images):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    figure = Figure(figsize=(7, 4))
    FigureCanvasAgg(figure)
    axes = figure.subplots()
    for label, image in images.items():
        axes.hist(brightness(image).ravel(), bins=128, range=(0, 1), density=True,
                  histtype="step", label=label)
    axes.set(xlabel="Weighted RGB brightness", ylabel="Density", title="Brightness distribution")
    axes.legend()
    figure.tight_layout()
    figure.savefig(path, dpi=120)


def evaluate_dataset(low_dir, high_dir, output, mode="compare", config=None,
                     gamma=0.5, sigma=30.0, limit=0, examples=3):
    config = ImprovedConfig() if config is None else config
    pairs = paired_files(low_dir, high_dir, limit)
    methods, configs = build_methods(mode, config, gamma, sigma)
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for number, (low_path, high_path) in enumerate(pairs, 1):
        print(f"[{number}/{len(pairs)}] {low_path.name}", flush=True)
        image, reference = load_image(low_path), load_image(high_path)
        if image.shape != reference.shape:
            raise ValueError(f"Image dimensions differ for {low_path.name}: {image.shape} vs {reference.shape}")
        visual = mode != "tune" and number <= examples
        panels, histograms = [], {"input": image, "reference": reference} if visual else {}
        for name, method in methods.items():
            start = time.perf_counter()
            result = method(image)
            elapsed = (time.perf_counter() - start) * 1000 if name != "input" else 0.0
            values = image_metrics(result, reference)
            rows.append({"image": low_path.name, "height": image.shape[0], "width": image.shape[1],
                         "method": name, **values, "ms": elapsed})
            if visual:
                panels.append((name.upper(), preview(result)))
                if name == "improved":
                    histograms["improved"] = result
        if visual:
            folder = output / "examples" / low_path.name
            folder.mkdir(parents=True, exist_ok=True)
            panels.append(("Reference", preview(reference)))
            save_image(folder / "comparison.png", comparison_image(panels))
            write_histogram(folder / "histogram.png", histograms)

    summary = []
    for name in methods:
        selected = [row for row in rows if row["method"] == name]
        summary.append({"method": name, "count": len(selected),
                        **{key: sum(row[key] for row in selected) / len(selected) for key in METRICS}})
    write_csv(output / "metrics.csv", ("image", "height", "width", "method", *METRICS), rows)
    write_csv(output / "summary.csv", ("method", "count", *METRICS), summary)
    metadata = {
        "mode": mode, "low_dir": str(low_dir), "high_dir": str(high_dir),
        "files": [low.name for low, _ in pairs], "gamma_baseline": gamma, "ssr_sigma": sigma,
        "msr_sigmas": [15, 80, 250], "improved_configs": {name: asdict(cfg) for name, cfg in configs.items()},
        "metrics": {"data_range": 1.0, "ssim_channel_axis": -1, "saturation_threshold": 0.98,
                    "brightness_rgb_weights": [0.2126, 0.7152, 0.0722],
                    "time": "algorithm only, milliseconds", "aggregation": "mean of per-image metrics"},
        "environment": {"python": platform.python_version(), "platform": platform.platform(),
                        "opencv": cv2.__version__, "numpy": np.__version__, "skimage": skimage.__version__},
    }
    (output / "run_config.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    if mode == "tune":
        best = max(summary, key=lambda row: (row["psnr"], row["ssim"]))
        (output / "best_config.json").write_text(json.dumps(asdict(configs[best["method"]]), indent=2),
                                                 encoding="utf-8")
        print(f"Best development PSNR: {best['method']} ({best['psnr']:.3f} dB)")
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--low", type=Path, default=Path("data/low"))
    parser.add_argument("--high", type=Path, default=Path("data/high"))
    parser.add_argument("--output", type=Path, default=Path("build/evaluation"))
    parser.add_argument("--mode", choices=("compare", "ablation", "tune"), default="compare")
    parser.add_argument("--config", type=Path, help="JSON ImprovedConfig, such as build/tuning/best_config.json")
    parser.add_argument("--limit", type=nonnegative_int, default=0)
    parser.add_argument("--examples", type=nonnegative_int, default=3)
    parser.add_argument("--gamma", type=positive_float, default=0.5, help="Gamma baseline exponent")
    parser.add_argument("--sigma", type=positive_float, default=30.0, help="SSR Gaussian sigma")
    for field in ("target", "max_gain", "fixed_gamma", "guided_eps", "gaussian_sigma",
                  "denoise_sigma_color", "sharpen_strength"):
        parser.add_argument("--" + field.replace("_", "-"), type=float, default=None)
    parser.add_argument("--guided-radius", type=int, default=None)
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        overrides = {field: getattr(args, field) for field in
                     ("target", "max_gain", "fixed_gamma", "guided_eps", "gaussian_sigma",
                      "denoise_sigma_color", "sharpen_strength", "guided_radius")
                     if getattr(args, field) is not None}
        config = replace(config, **overrides)
        evaluate_dataset(args.low, args.high, args.output, args.mode, config,
                         args.gamma, args.sigma, args.limit, args.examples)
        print(f"Results: {args.output}")
        return 0
    except (OSError, ValueError, cv2.error) as error:
        print(f"Evaluation failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nEvaluation interrupted.", file=sys.stderr)
        sys.exit(130)
