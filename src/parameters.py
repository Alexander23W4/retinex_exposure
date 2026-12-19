"""Load, validate and apply the shared algorithm parameter file."""

import argparse
import json
import math
import os
import sys
import tempfile
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from .algorithms import ImprovedConfig

DEFAULT_PARAMETERS = Path(__file__).resolve().parents[1] / "config" / "algorithms.json"


def positive_number(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


@dataclass(frozen=True)
class AlgorithmParameters:
    gamma: float = 0.5
    clahe_clip_limit: float = 2.0
    clahe_tile_grid_size: int = 8
    ssr_sigma: float = 30.0
    msr_sigmas: tuple = (15, 80, 250)
    improved: ImprovedConfig = field(default_factory=ImprovedConfig)

    def __post_init__(self):
        for name in ("gamma", "clahe_clip_limit", "ssr_sigma"):
            if not positive_number(getattr(self, name)):
                raise ValueError(f"{name} must be finite and positive")
        if type(self.clahe_tile_grid_size) is not int or self.clahe_tile_grid_size < 1:
            raise ValueError("clahe_tile_grid_size must be a positive integer")
        if not isinstance(self.msr_sigmas, tuple) or not self.msr_sigmas or not all(
            positive_number(sigma) for sigma in self.msr_sigmas
        ):
            raise ValueError("msr_sigmas must contain positive finite numbers")
        if not isinstance(self.improved, ImprovedConfig):
            raise ValueError("improved must be an ImprovedConfig")


def parameters_from_data(data):
    if not isinstance(data, dict) or not data:
        raise ValueError("Parameter file must contain a nonempty JSON object")
    improved_fields = {item.name for item in fields(ImprovedConfig)}
    if set(data) <= improved_fields:
        return AlgorithmParameters(improved=ImprovedConfig(**data))
    required = {item.name for item in fields(AlgorithmParameters)}
    if set(data) != required or not isinstance(data["improved"], dict):
        raise ValueError(f"Parameter file must contain {sorted(required)}")
    if set(data["improved"]) != improved_fields:
        raise ValueError(f"Improved parameters must contain {sorted(improved_fields)}")
    if not isinstance(data["msr_sigmas"], (list, tuple)):
        raise ValueError("msr_sigmas must be a list")
    try:
        return AlgorithmParameters(**{**data, "msr_sigmas": tuple(data["msr_sigmas"]),
                                      "improved": ImprovedConfig(**data["improved"])})
    except TypeError as error:
        raise ValueError(f"Invalid parameters: {error}") from error


def load_parameters(path=None):
    path = DEFAULT_PARAMETERS if path is None else Path(path)
    return parameters_from_data(json.loads(path.read_text(encoding="utf-8")))


def write_parameters(path, parameters):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(asdict(parameters), stream, indent=2, allow_nan=False)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    apply = commands.add_parser("apply", help="Validate and apply a tuned configuration")
    apply.add_argument("--source", type=Path, required=True)
    apply.add_argument("--destination", type=Path, default=DEFAULT_PARAMETERS)
    args = parser.parse_args(argv)
    try:
        parameters = load_parameters(args.source)
        write_parameters(args.destination, parameters)
        print(f"Applied {args.source} to {args.destination}")
        return 0
    except (OSError, ValueError, TypeError) as error:
        print(f"Parameter update failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
