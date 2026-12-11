import json
import unittest
from contextlib import redirect_stdout
from io import StringIO

from src.cli import main
from src.truthcheck import adjudicate, effective_limits


class EffectiveLimitsTests(unittest.TestCase):
    def test_takes_minimum_of_present_values(self):
        self.assertEqual(
            effective_limits({"cpu": 32, "mem_gb": 64}, {"cpu": 2, "mem_gb": 4}),
            {"cpu": 2, "mem_gb": 4},
        )

    def test_keeps_lower_reported_value(self):
        self.assertEqual(
            effective_limits({"cpu": 1, "mem_gb": 2}, {"cpu": 8, "mem_gb": 9}),
            {"cpu": 1, "mem_gb": 2},
        )

    def test_omits_missing_keys(self):
        self.assertEqual(
            effective_limits({"cpu": 4}, {"mem_gb": 8}),
            {"cpu": 4, "mem_gb": 8},
        )
        self.assertEqual(effective_limits({}, {}), {})

    def test_ignores_none_and_os(self):
        self.assertEqual(
            effective_limits(
                {"cpu": None, "os": "ExampleOS"},
                {"cpu": 2, "os": "ExampleOS"},
            ),
            {"cpu": 2},
        )


class AdjudicateTests(unittest.TestCase):
    def test_insufficient_evidence_when_measured_empty(self):
        result = adjudicate({"cpu": 32, "mem_gb": 64}, {})
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertEqual(result["trusted_source"], "none")
        self.assertEqual(result["discrepancies"], [])
        self.assertEqual(result["effective"], {"cpu": 32, "mem_gb": 64})

    def test_consistent(self):
        result = adjudicate(
            {"cpu": 2, "mem_gb": 4, "os": "ExampleOS 1.0"},
            {"cpu": 2, "mem_gb": 4, "os": "exampleos 1.0"},
        )
        self.assertEqual(result["status"], "consistent")
        self.assertEqual(result["trusted_source"], "both")
        self.assertEqual(result["discrepancies"], [])
        self.assertEqual(result["effective"], {"cpu": 2, "mem_gb": 4})

    def test_os_substring_match_is_case_insensitive(self):
        result = adjudicate(
            {"cpu": 2, "mem_gb": 4, "os": "exampleos 2.1"},
            {"cpu": 2, "mem_gb": 4, "os": "ExampleOS"},
        )
        self.assertEqual(result["status"], "consistent")
        self.assertEqual(result["trusted_source"], "both")

    def test_os_mismatch_is_partial(self):
        result = adjudicate(
            {"cpu": 2, "mem_gb": 4, "os": "ExampleOS"},
            {"cpu": 2, "mem_gb": 4, "os": "TinyLinux"},
        )
        self.assertEqual(result["status"], "partial_mismatch")
        self.assertEqual(result["trusted_source"], "measured")
        self.assertEqual(result["discrepancies"], [])

    def test_small_cpu_overreport_is_partial(self):
        result = adjudicate({"cpu": 3, "mem_gb": 4}, {"cpu": 2, "mem_gb": 4})
        self.assertEqual(result["status"], "partial_mismatch")
        self.assertEqual(result["trusted_source"], "measured")
        self.assertEqual(
            result["discrepancies"],
            [{"key": "cpu", "reported": 3, "measured": 2, "ratio": 1.5}],
        )

    def test_small_mem_overreport_is_partial(self):
        result = adjudicate({"cpu": 2, "mem_gb": 12}, {"cpu": 2, "mem_gb": 8})
        self.assertEqual(result["status"], "partial_mismatch")
        self.assertEqual(result["discrepancies"][0]["key"], "mem_gb")
        self.assertEqual(result["discrepancies"][0]["ratio"], 1.5)

    def test_ratio_at_boundary_is_hostview_leak(self):
        result = adjudicate({"cpu": 4}, {"cpu": 2})
        self.assertEqual(result["status"], "hostview_leak")
        self.assertEqual(result["trusted_source"], "measured")
        self.assertEqual(result["discrepancies"][0]["ratio"], 2.0)


class CliTests(unittest.TestCase):
    def test_cli_hostview_leak_exit_one(self):
        buf = StringIO()
        with redirect_stdout(buf):
            code = main(["--reported-cpu", "32", "--measured-cpu", "2",
                         "--reported-mem-gb", "64", "--measured-mem-gb", "8"])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(buf.getvalue())["status"], "hostview_leak")

    def test_cli_consistent_exit_zero(self):
        buf = StringIO()
        with redirect_stdout(buf):
            code = main(["--reported-cpu", "2", "--measured-cpu", "2"])
        self.assertEqual(code, 0)

    def test_cli_no_measured_exit_two(self):
        buf = StringIO()
        with redirect_stdout(buf):
            code = main(["--reported-cpu", "32"])
        self.assertEqual(code, 2)

    def test_custom_hostview_ratio(self):
        result = adjudicate({"cpu": 6}, {"cpu": 2}, hostview_ratio=4.0)
        self.assertEqual(result["status"], "partial_mismatch")


if __name__ == "__main__":
    unittest.main()
