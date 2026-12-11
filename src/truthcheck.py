"""Adjudicate self-reported sandbox specs against measured limits.

Pure functions only: no IO, no environment probing, no cgroup reading.
Callers supply both the reported view (which may leak the host) and the
measured view (cgroup quota, os-release, etc.).
"""

LIMIT_KEYS = ("cpu", "mem_gb")


def _present(value):
    return value is not None


def effective_limits(reported, measured):
    """Return the effective value per limit key: min of present values."""
    reported = reported or {}
    measured = measured or {}
    effective = {}
    for key in LIMIT_KEYS:
        values = [d[key] for d in (reported, measured) if _present(d.get(key))]
        if values:
            effective[key] = min(values)
    return effective


def _ratio(reported, measured):
    if reported is None or measured is None or measured == 0:
        return None
    return reported / measured


def _os_matches(reported_os, measured_os):
    """Case-insensitive substring match in either direction counts as match."""
    if reported_os is None or measured_os is None:
        return True
    a = str(reported_os).strip().lower()
    b = str(measured_os).strip().lower()
    if not a or not b:
        return True
    return a in b or b in a


def adjudicate(reported, measured, hostview_ratio=2.0):
    """Adjudicate reported specs against measured limits.

    Status is one of: insufficient_evidence, hostview_leak,
    partial_mismatch, consistent.
    """
    reported = reported or {}
    measured = measured or {}
    effective = effective_limits(reported, measured)

    if not measured:
        return {
            "status": "insufficient_evidence",
            "discrepancies": [],
            "effective": effective,
            "trusted_source": "none",
        }

    discrepancies = []
    leak = False
    for key in LIMIT_KEYS:
        rep = reported.get(key)
        mea = measured.get(key)
        if rep is None or mea is None:
            continue
        if rep > mea:
            ratio = _ratio(rep, mea)
            discrepancies.append({
                "key": key,
                "reported": rep,
                "measured": mea,
                "ratio": ratio,
            })
            if ratio is not None and ratio >= hostview_ratio:
                leak = True

    os_mismatch = not _os_matches(reported.get("os"), measured.get("os"))

    if leak:
        status, trusted = "hostview_leak", "measured"
    elif discrepancies or os_mismatch:
        status, trusted = "partial_mismatch", "measured"
    else:
        status, trusted = "consistent", "both"

    return {
        "status": status,
        "discrepancies": discrepancies,
        "effective": effective,
        "trusted_source": trusted,
    }
