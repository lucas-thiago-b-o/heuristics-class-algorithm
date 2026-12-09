"""Resumo por instância: ordem, médias, tempos e melhor solução final."""
from contextlib import redirect_stdout
import csv
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

import executar


METHODS = ["HC1", "HC1+BL1", "HC1+BL2", "HC2", "HC2+BL1", "HC2+BL2",
           "HC3", "HC3+BL1", "HC3+BL2", "HC2+ILS", "HC3+ILS", "MS-HC3"]


def read_rows(path):
    with path.open(newline="", encoding="utf-8") as source:
        return list(csv.DictReader(source))


class ConsoleSummaryChecks(unittest.TestCase):
    def test_percentage_compares_current_and_previous_mq(self):
        for current, previous, expected in [(3, 2, 50), (1, 2, -50),
                                            (0, 2, -100), (2, 2, 0),
                                            (1, None, None), (1, 0, None), (0, 0, None)]:
            with self.subTest(current=current, previous=previous):
                self.assertEqual(executar.mq_percentage_change(current, previous), expected)
        self.assertEqual(executar.format_percentage(50), "+50.00%")
        self.assertEqual(executar.format_percentage(-50), "-50.00%")
        self.assertEqual(executar.format_percentage(-0.00001), "+0.00%")
        self.assertEqual(executar.format_percentage(None), "n/d")

    def test_time_units_follow_measured_duration(self):
        for value, expected in [(0, "0.00ms"), (2.5, "2.50ms"),
                                (999, "999.00ms"), (1000, "1.00s"),
                                (59_000, "59.00s"), (60_000, "1.00m"),
                                (3_600_000, "1.00h"), (86_400_000, "1.00d")]:
            with self.subTest(milliseconds=value):
                self.assertEqual(executar.format_duration(value), expected)

    def test_method_summary_uses_arithmetic_mean_and_adds_construction_to_bl(self):
        rows = [dict(method="HC1+BL1", seed=1, mq=1.0, ms=1),
                dict(method="HC1+BL1", seed=2, mq=3.0, ms=2),
                dict(method="HC1+BL1", seed=3, mq=2.0, ms=9)]
        times = {("HC1", 1): 3, ("HC1", 2): 6, ("HC1", 3): 9}
        summary = executar.summarize_console_method(rows, times)
        self.assertEqual(summary["mean_mq"], 2.0)
        self.assertEqual(summary["best_mq"], 3.0)
        self.assertEqual(summary["mean_ms"], 10.0)
        self.assertEqual([row["ms"] for row in rows], [1, 2, 9])

    def test_final_uses_best_mq_but_mean_total_time_per_repetition(self):
        rows = [dict(method="HC1", seed=1, mq=1.0, ms=1),
                dict(method="HC3+ILS", seed=1, mq=2.0, ms=2),
                dict(method="MS-HC3", seed=1, mq=3.0, ms=3),
                dict(method="HC1", seed=2, mq=0.5, ms=4),
                dict(method="HC3+ILS", seed=2, mq=4.0, ms=5),
                dict(method="MS-HC3", seed=2, mq=2.0, ms=6)]
        result = executar.final_instance_result(rows)
        self.assertEqual(result["best_mq"], 4.0)
        self.assertEqual(result["method"], "HC3+ILS")
        self.assertEqual(result["seed"], 2)
        self.assertEqual(result["mean_mq"], 3.5)
        self.assertEqual(result["mean_ms"], 10.5)
        rows[-1]["mq"] = 5.0
        self.assertEqual(executar.final_instance_result(rows)["method"], "MS-HC3")

    def assert_time_matches(self, rendered, milliseconds):
        match = re.fullmatch(r"(\d+\.\d{2})(ms|s|m|h|d)", rendered)
        self.assertIsNotNone(match, rendered)
        units = {"ms": 1, "s": 1000, "m": 60_000, "h": 3_600_000, "d": 86_400_000}
        scale = units[match[2]]
        self.assertAlmostEqual(float(match[1]) * scale, milliseconds,
                               delta=0.0051 * scale)

    def test_console_groups_instances_and_matches_saved_measurements(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inputs = root / "entradas"
            inputs.mkdir()
            (inputs / "a").write_text("A B\nB C\n", encoding="utf-8")
            (inputs / "b").write_text("node Isolado\n", encoding="utf-8")
            arguments = ["executar.py", "--instancias", str(inputs), "--saida",
                         str(root / "results"), "--repeticoes", "2", "--iteracoes", "2"]
            output = io.StringIO()
            original_construct = executar.construct

            def check_header(*args, **kwargs):
                self.assertIn("a: 3 módulos, 2 dependências\n", output.getvalue())
                return original_construct(*args, **kwargs)

            with patch.object(sys, "argv", arguments), \
                    patch("executar.secrets.randbits", return_value=123456), \
                    patch("executar.construct", side_effect=check_header), redirect_stdout(output):
                self.assertEqual(executar.main(), 0)
            lines = [line for line in output.getvalue().splitlines() if line]
            expected_labels = ["MQ " + method.replace("+", " + ") for method in METHODS]
            self.assertEqual(len(lines), 28)
            folder = executar.find_results_directory(root / "results")
            rows = read_rows(folder / "execucoes.csv") + read_rows(folder / "ils-execucoes.csv")
            metadata = json.loads((folder / "ambiente.json").read_text(encoding="utf-8"))
            self.assertEqual(metadata["first_seed"], 123456)
            self.assertEqual(len(metadata["console_summary"]["instances"]), 2)
            for offset, name, header in [(0, "a", "a: 3 módulos, 2 dependências"),
                                         (14, "b", "b: 1 módulos, 0 dependências")]:
                block = lines[offset:offset + 14]
                self.assertEqual(block[0], header)
                self.assertEqual([line.split(":", 1)[0] for line in block[1:13]], expected_labels)
                self.assertTrue(block[13].startswith("Final MQ: "))
                measured = [r for r in rows if r["instance"] == name]
                previous_mean = None
                for method, line in zip(METHODS, block[1:13]):
                    samples = [r for r in measured if r["method"] == method]
                    fields = line.split(": ", 1)[1].split()
                    quality, duration = fields[:2]
                    mean_quality = sum(float(r["mq"]) for r in samples) / 2
                    self.assertEqual(quality, f"{mean_quality:.4f}")
                    if previous_mean is None:
                        self.assertEqual(len(fields), 2)
                    else:
                        self.assertEqual(len(fields), 3)
                        percentage = fields[2]
                        if previous_mean == 0:
                            self.assertEqual(percentage, "n/d")
                        else:
                            expected_change = 100 * (mean_quality / previous_mean - 1)
                            self.assertAlmostEqual(float(percentage.rstrip("%")), expected_change,
                                                   delta=0.0051)
                            self.assertRegex(percentage, r"^[+-]\d+\.\d{2}%$")
                    previous_mean = mean_quality
                    elapsed = sum(float(r["ms"]) for r in samples)
                    if "+BL" in method:
                        elapsed += sum(float(r["ms"]) for r in measured
                                       if r["method"] == method.split("+")[0])
                    self.assert_time_matches(duration, elapsed / 2)
                quality, duration = block[13].split(": ", 1)[1].split()
                self.assertEqual(quality, f"{max(float(r['mq']) for r in measured):.4f}")
                self.assert_time_matches(duration, sum(float(r["ms"]) for r in measured) / 2)
            for legacy in ["Semente", "Resultados desta execução", "DP=", "mediana=",
                           "medições gravadas", "concluído", "Initial MQ", "MS HC3 + ILS"]:
                self.assertNotIn(legacy, output.getvalue())


if __name__ == "__main__":
    unittest.main()
