"""Verifica o sorteio automático e o registro das sementes no comando ILS."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import executar_ils
from ils import default_strength
from smc import read_graph


class ILSCommandChecks(unittest.TestCase):
    def test_each_run_draws_records_and_uses_an_automatic_seed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inputs = root / "instances"
            inputs.mkdir()
            (inputs / "exemplo").write_text("A B\nB C\nC A\nD E\n", encoding="utf-8")
            graph = read_graph(inputs / "exemplo")
            output = root / "results"
            arguments = ["executar_ils.py", "--instancias", str(inputs),
                         "--saida", str(output), "--repeticoes", "2", "--iteracoes", "2"]
            expected_seeds = [3141592653, 2718281828]
            with patch("executar_ils.secrets.randbits", side_effect=expected_seeds) as draw:
                for first_seed in expected_seeds:
                    previous = set(output.iterdir()) if output.exists() else set()
                    with patch.object(sys, "argv", arguments), redirect_stdout(io.StringIO()):
                        self.assertEqual(executar_ils.main(), 0)
                    folder, = set(output.iterdir()) - previous
                    metadata = json.loads((folder / "ils-ambiente.json").read_text(encoding="utf-8"))
                    self.assertEqual(metadata["first_seed"], first_seed)
                    self.assertEqual(metadata["seed_source"], "automatic")
                    parts = json.loads((folder / "ils-particoes.json").read_text(encoding="utf-8"))
                    self.assertEqual(len(parts), 6)
                    self.assertEqual({p["seed"] for p in parts}, {first_seed, first_seed + 1})
                    for part in parts:
                        labels, quality, _, _, _ = executar_ils.run_method(
                            graph, part["method"], part["seed"], 2,
                            default_strength(graph.n), metadata["acceptance"])
                        self.assertEqual(part["labels"], labels)
                        self.assertEqual(part["mq"], quality)
            self.assertEqual(draw.call_count, 2)
            self.assertEqual(draw.call_args_list[0].args, (32,))
            self.assertEqual(draw.call_args_list[1].args, (32,))

    def test_manual_seed_option_is_rejected_before_creating_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "results"
            result = subprocess.run(
                [sys.executable, str(executar_ils.ROOT / "executar_ils.py"),
                 "--semente", "12345", "--saida", str(output)],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("unrecognized arguments: --semente", result.stderr)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
