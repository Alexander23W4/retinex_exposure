"""Process the local TM-DIED testbench and build a visual report."""

import argparse
import html
import json
import sys
from dataclasses import asdict, replace
from pathlib import Path
from urllib.parse import quote

import cv2
import numpy as np

from . import algorithms
from .main import load_image, positive_float, save_image
from .parameters import load_parameters
from .targets import image_sources
from .visualize import render_decomposition

ALGORITHMS = ("gamma", "clahe", "ssr", "msr", "improved")


def nonnegative_int(value):
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("expected an integer greater than or equal to zero")
    return number


def resize_input(image, max_side):
    height, width = image.shape[:2]
    if max_side == 0 or max(height, width) <= max_side:
        return image
    scale = max_side / max(height, width)
    size = (max(1, round(width * scale)), max(1, round(height * scale)))
    return cv2.resize(image, size, interpolation=cv2.INTER_AREA)


def preview(image, width=420, height=280):
    h, w = image.shape[:2]
    scale = min(width / w, height / h)
    size = (max(1, round(w * scale)), max(1, round(h * scale)))
    interpolation = cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR
    return cv2.resize(image, size, interpolation=interpolation)


def comparison_image(panels):
    tile_width, tile_height, header = 420, 280, 30
    rows = (len(panels) + 2) // 3
    canvas = np.full((rows * (tile_height + header), 3 * tile_width, 3), 20, np.uint8)
    for index, (label, thumb) in enumerate(panels):
        row, col = divmod(index, 3)
        x, y = col * tile_width, row * (tile_height + header)
        h, w = thumb.shape[:2]
        left, top = x + (tile_width - w) // 2, y + header + (tile_height - h) // 2
        canvas[top:top + h, left:left + w] = np.rint(np.clip(thumb, 0, 1) * 255).astype(np.uint8)
        cv2.putText(canvas, label, (x + 10, y + 21), cv2.FONT_HERSHEY_SIMPLEX,
                    0.55, (242, 242, 242), 1, cv2.LINE_AA)
    return canvas.astype(np.float32) / np.float32(255)


def process_image(source, output, names, max_side, parameters=None):
    parameters = load_parameters() if parameters is None else parameters
    image = resize_input(load_image(source), max_side)
    folder = output / source.name
    folder.mkdir(parents=True, exist_ok=True)
    save_image(folder / "input.png", image)
    panels = [("Input", preview(image))]
    for name in names:
        if name == "gamma":
            result = algorithms.gamma(image, gamma=parameters.gamma)
        elif name == "clahe":
            result = algorithms.clahe(image, parameters.clahe_clip_limit, parameters.clahe_tile_grid_size)
        elif name == "ssr":
            result = algorithms.ssr(image, sigma=parameters.ssr_sigma)
        elif name == "msr":
            result = algorithms.msr(image, parameters.msr_sigmas)
        else:
            result, maps = algorithms.improved(image, parameters.improved)
            save_image(folder / "decomposition.png", render_decomposition(image, result, maps))
            del maps
        save_image(folder / f"{name}.png", result)
        panels.append((name.upper(), preview(result)))
        del result
    save_image(folder / "comparison.png", comparison_image(panels))


def write_index(output, sources, names, max_side):
    sections = []
    for source in sources:
        folder = quote(source.name, safe="")
        links = ["input", *names, "comparison"]
        if "improved" in names:
            links.append("decomposition")
        link_html = " · ".join(
            f'<a href="{folder}/{name}.png">{html.escape(name)}</a>' for name in links
        )
        sections.append(
            f'<section><h2>{html.escape(source.name)}</h2>'
            f'<a href="{folder}/comparison.png"><img loading="lazy" '
            f'src="{folder}/comparison.png" alt="Algorithm comparison"></a>'
            f'<p>{link_html}</p></section>'
        )
    resolution = "original resolution" if max_side == 0 else f"maximum side {max_side}px"
    page = (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Image testbench</title><style>'
        'body{font:16px system-ui,sans-serif;max-width:1320px;margin:24px auto;padding:0 16px;'
        'background:#181818;color:#eee}section{margin:32px 0}img{max-width:100%;height:auto}'
        'a{color:#9bcaff}h2{overflow-wrap:anywhere}</style>'
        f'<h1>Image testbench</h1><p>{len(sources)} images, {resolution} · '
        '<a href="run_config.json">Parameters</a></p>'
        + "".join(sections) + "</html>"
    )
    (output / "index.html").write_text(page, encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=Path("data/testbench/tm_died"))
    parser.add_argument("--input-target", help="Image directory or comma-separated image paths")
    parser.add_argument("--output", type=Path, default=Path("build/testbench"))
    parser.add_argument("--algorithms", nargs="+", choices=ALGORITHMS, default=ALGORITHMS)
    parser.add_argument("--max-side", type=nonnegative_int, default=1280,
                        help="resize before processing; 0 keeps the original resolution")
    parser.add_argument("--limit", type=nonnegative_int, default=0, help="maximum images, 0 means all")
    parser.add_argument("--config", type=Path, help="Algorithm parameter JSON")
    parser.add_argument("--gamma", type=positive_float, help="Override the Gamma exponent")
    parser.add_argument("--sigma", type=positive_float, help="Override the SSR Gaussian sigma")
    args = parser.parse_args(argv)
    if len(set(args.algorithms)) != len(args.algorithms):
        parser.error("algorithm names must be unique")
    if "improved" in args.algorithms and not callable(getattr(getattr(cv2, "ximgproc", None), "guidedFilter", None)):
        parser.error("improved requires opencv-contrib-python with ximgproc.guidedFilter")
    try:
        parameters = load_parameters(args.config)
        parameters = replace(parameters,
                             gamma=args.gamma if args.gamma is not None else parameters.gamma,
                             ssr_sigma=args.sigma if args.sigma is not None else parameters.ssr_sigma)
        sources = image_sources(args.input_dir, args.input_target)
        if args.limit:
            sources = sources[:args.limit]
        if not sources:
            raise ValueError(f"No supported images in {args.input_dir}")
        args.output.mkdir(parents=True, exist_ok=True)
        completed, failed = [], []
        for number, source in enumerate(sources, 1):
            print(f"[{number}/{len(sources)}] {source.name}", flush=True)
            try:
                process_image(source, args.output, args.algorithms, args.max_side, parameters)
                completed.append(source)
            except (OSError, ValueError, cv2.error) as error:
                failed.append(source)
                print(f"Failed {source.name}: {error}", file=sys.stderr)
        write_index(args.output, completed, args.algorithms, args.max_side)
        (args.output / "run_config.json").write_text(json.dumps(asdict(parameters), indent=2) + "\n",
                                                     encoding="utf-8")
        print(f"Report: {args.output / 'index.html'}")
        return 1 if failed else 0
    except (OSError, ValueError) as error:
        print(f"Testbench failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nTestbench interrupted.", file=sys.stderr)
        sys.exit(130)
