#!/usr/bin/env python3
"""Inspect Panodrome's SPZ-derived depth-mask binary without promoting it to measured depth.

Binary layout: uint16-le width, uint16-le height, then width*height float32-le samples.
The file stores distances derived from Gaussian-splat point positions. Its coordinate
scale is not metric unless an independent calibration is supplied.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path
from typing import Any


def inspect_depth_blob(path: Path) -> tuple[dict[str, Any], list[float]]:
    raw = path.read_bytes()
    if len(raw) < 4:
        raise ValueError("file is shorter than the 4-byte dimension header")

    width, height = struct.unpack_from("<HH", raw, 0)
    if not (1 <= width <= 8192 and 1 <= height <= 4096):
        raise ValueError(f"unsupported dimensions: {width}x{height}")
    count = width * height
    expected = 4 + count * 4
    if len(raw) != expected:
        raise ValueError(f"byte length mismatch: expected {expected}, got {len(raw)}")
    if count > 8_000_000:
        raise ValueError("depth grid exceeds the 8-million-sample safety limit")

    values = [item[0] for item in struct.iter_unpack("<f", raw[4:])]
    if not all(math.isfinite(v) and v > 0.0 for v in values):
        raise ValueError("depth samples must all be finite and positive")

    ordered = sorted(values)

    def percentile(p: float) -> float:
        position = (len(ordered) - 1) * p
        lo = int(position)
        hi = min(lo + 1, len(ordered) - 1)
        weight = position - lo
        return ordered[lo] * (1.0 - weight) + ordered[hi] * weight

    report = {
        "format": "panodrome-depth-mask/uint16le-width-height+float32le",
        "path": str(path),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "width": width,
        "height": height,
        "sample_count": count,
        "dtype": "float32-le",
        "stored_range": {
            "min": round(ordered[0], 6),
            "p01": round(percentile(0.01), 6),
            "median": round(percentile(0.50), 6),
            "p99": round(percentile(0.99), 6),
            "max": round(ordered[-1], 6),
        },
        "provenance": "derived_from_gaussian_splat_point_positions",
        "units": "unknown_without_external_calibration",
        "metric_status": "unverified",
        "engine_eligible_for_metric_build": False,
        "note": (
            "This artifact is a splat-derived appearance/hole-fill depth mask. "
            "Its numeric range is not proof of metres or survey accuracy."
        ),
    }
    return report, values


def write_calibrated_npy(
    output: Path, values: list[float], width: int, height: int,
    unit_scale_to_meters: float, calibration_reference: str,
) -> None:
    if not math.isfinite(unit_scale_to_meters) or unit_scale_to_meters <= 0:
        raise ValueError("--unit-scale-to-meters must be a finite positive number")
    if not calibration_reference.strip():
        raise ValueError("--calibration-reference must describe an independent reference")

    # NumPy v1.0 file: little-endian float32, C-order, (height, width).
    header = (
        "{'descr': '<f4', 'fortran_order': False, "
        f"'shape': ({height}, {width}), }}"
    ).encode("latin1")
    preamble_len = 10
    padding = (16 - ((preamble_len + len(header) + 1) % 16)) % 16
    header += b" " * padding + b"\n"

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as stream:
        stream.write(b"\x93NUMPY")
        stream.write(bytes((1, 0)))
        stream.write(struct.pack("<H", len(header)))
        stream.write(header)
        for start in range(0, len(values), 4096):
            chunk = values[start:start + 4096]
            scaled = [v * unit_scale_to_meters for v in chunk]
            stream.write(struct.pack(f"<{len(scaled)}f", *scaled))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="SPZ-derived .bin depth mask")
    parser.add_argument("--output-npy", type=Path, help="optional calibrated NumPy depth output")
    parser.add_argument("--unit-scale-to-meters", type=float)
    parser.add_argument("--calibration-reference", default="")
    args = parser.parse_args()

    try:
        report, values = inspect_depth_blob(args.input)
        if args.output_npy:
            if args.unit_scale_to_meters is None or not args.calibration_reference.strip():
                raise ValueError(
                    "NPY export requires both --unit-scale-to-meters and "
                    "--calibration-reference; uncalibrated coordinates are never exported as metres"
                )
            width, height = report["width"], report["height"]
            write_calibrated_npy(
                args.output_npy, values, width, height,
                args.unit_scale_to_meters, args.calibration_reference,
            )
            report["calibrated_export"] = {
                "path": str(args.output_npy),
                "units": "metres",
                "status": "externally_scaled_estimate_not_survey",
                "unit_scale_to_meters": args.unit_scale_to_meters,
                "calibration_reference": args.calibration_reference,
                "engine_mode": "estimated_only",
            }
        elif args.unit_scale_to_meters is not None or args.calibration_reference.strip():
            raise ValueError("calibration options are only valid together with --output-npy")

        print(json.dumps(report, indent=2))
        return 0
    except (OSError, ValueError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
