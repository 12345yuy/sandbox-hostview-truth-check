"""CLI wrapper for truthcheck: argument parsing and IO live here only."""

import argparse
import json
import sys

from .truthcheck import adjudicate

EXIT_CODES = {
    "consistent": 0,
    "hostview_leak": 1,
    "partial_mismatch": 1,
    "insufficient_evidence": 2,
}


def _normalize_number(value):
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def build_parser():
    parser = argparse.ArgumentParser(
        prog="sandbox-hostview-truth-check",
        description="Adjudicate reported sandbox specs against measured limits.",
    )
    parser.add_argument("--reported-cpu", type=float, default=None)
    parser.add_argument("--measured-cpu", type=float, default=None)
    parser.add_argument("--reported-mem-gb", type=float, default=None)
    parser.add_argument("--measured-mem-gb", type=float, default=None)
    parser.add_argument("--reported-os", default=None)
    parser.add_argument("--measured-os", default=None)
    return parser


def collect_args(args, prefix):
    out = {}
    cpu = getattr(args, prefix + "cpu")
    mem = getattr(args, prefix + "mem_gb")
    os_name = getattr(args, prefix + "os")
    if cpu is not None:
        out["cpu"] = _normalize_number(cpu)
    if mem is not None:
        out["mem_gb"] = _normalize_number(mem)
    if os_name is not None:
        out["os"] = os_name
    return out


def main(argv=None):
    args = build_parser().parse_args(argv)
    reported = collect_args(args, "reported_")
    measured = collect_args(args, "measured_")
    result = adjudicate(reported, measured)
    json.dump(result, sys.stdout, sort_keys=True)
    sys.stdout.write("\n")
    return EXIT_CODES[result["status"]]


if __name__ == "__main__":
    sys.exit(main())
