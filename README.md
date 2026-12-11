# sandbox-hostview-truth-check

Adjudicates a cloud sandbox agent's self-reported hardware specs against the
limits actually measured inside the sandbox: cgroup CPU and memory quota, plus
`os-release` identity. It is deliberately **not** a cgroup reader. Callers
measure both sides and supply them; this tool only compares them, ranks the
evidence, and returns a verdict. When the reported CPU or memory is at least `hostview_ratio` times
the measured quota, the report is treated as leaking the host view,
and the measured values win.

## Where the idea comes from

A newly claimed cloud sandbox shipped with a default agent that confidently
described a large, host-like machine: many cores, a large amount of RAM, and
one OS identity. Measuring directly inside the sandbox told a different story:
a much smaller cgroup quota for CPU and memory, and a different `os-release`
string. The agent was not inventing data on purpose; it was reporting the host
it could see through the sandbox's abstractions. This tool exists to catch that
class of mistake generically, without trusting either side blindly.

The scenario is described with invented, generic wording: no platform name, no
IP addresses, and no real specs. Every number in the examples is illustrative.

## Design notes

**Trust ranking.** Measured values outrank reported values. Reported specs are
useful context, but they never override a measurement.

**Host-view ratio.** A report is a suspected host-view leak when the reported
CPU or memory is at or above `hostview_ratio` (default 2.0) times the
measured value. A host presenting as a smaller quota is the canonical
shape: the agent saw the host, while the sandbox enforces the cgroup limit.

**Status values.**

| status | meaning |
| --- | --- |
| `consistent` | Reported values agree with measured values within tolerance. |
| `partial_mismatch` | A dimension disagrees, but not as a plausible host-view multiple. |
| `hostview_leak` | A reported value is at least `hostview_ratio` times the measured quota on at least one dimension. |
| `insufficient_evidence` | A side or field is missing, so no verdict can be reached. |

**Shell-only scope.** One CLI, no server, no daemon, no network. It reads
arguments, prints JSON, and exits. It never
shells out to `/proc`, `cgget`, or `os-release`; callers supply both sides.
Python 3 standard library only.

## Usage

    PYTHONPATH=. python3 -m src.cli \
      --reported-cpu 32 --measured-cpu 2 \
      --reported-mem-gb 64 --measured-mem-gb 8

Exit codes:

- `0` — `consistent`
- `1` — `partial_mismatch` or `hostview_leak` (measured values win)
- `2` — `insufficient_evidence` or invalid input

Output is a single JSON object:

    {"discrepancies": [{"key": "cpu", "measured": 2, "ratio": 16.0, "reported": 32}, {"key": "mem_gb", "measured": 8, "ratio": 8.0, "reported": 64}], "effective": {"cpu": 2, "mem_gb": 8}, "status": "hostview_leak", "trusted_source": "measured"}

All example values above are invented and clearly illustrative only.

## Tests

    PYTHONPATH=. python3 -m unittest discover -s test -v

## License

MIT. See `LICENSE`.
