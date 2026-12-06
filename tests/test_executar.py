"""Verifica sementes, opções e arquivos da interface de linha de comando unificada."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import executar
from heuristics_class_algorithm.ils import default_strength
from heuristics_class_algorithm.smc import read_graph


class ExecutionCommandChecks(unittest.TestCase):
    def test_each_run_draws_records_and_uses_an_automatic_seed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inputs = root / "instances"
            inputs.mkdir()
            (inputs / "exemplo").write_text("A B\nB C\nC A\nD E\n", encoding="utf-8")
            graph = read_graph(inputs / "exemplo")
            output = root / "results"
            arguments = ["executar.py", "--instancias", str(inputs),
                         "--saida", str(output), "--repeticoes", "2", "--iteracoes", "2"]
            expected_seeds = [3141592653, 2718281828]
            with patch("executar.secrets.randbits", side_effect=expected_seeds) as draw:
                for first_seed in expected_seeds:
                    previous = set(output.iterdir()) if output.exists() else set()
                    with patch.object(sys, "argv", arguments), redirect_stdout(io.StringIO()):
                        self.assertEqual(executar.main(), 0)
                    folder, = set(output.iterdir()) - previous
                    self.assertTrue(all((folder / name).is_file() for name in [
                        "execucoes.csv", "resumo.csv", "particoes.json", "ambiente.json",
                        "ils-execucoes.csv", "ils-resumo.csv", "ils-particoes.json", "ils-ambiente.json"]))
                    metadata = json.loads((folder / "ils-ambiente.json").read_text(encoding="utf-8"))
                    self.assertEqual(metadata["first_seed"], first_seed)
                    self.assertEqual(metadata["seed_source"], "automatic")
                    self.assertTrue(metadata["ils_enabled"])
                    baseline = json.loads((folder / "particoes.json").read_text(encoding="utf-8"))
                    self.assertEqual(len(baseline), 18)
                    self.assertEqual({p["seed"] for p in baseline}, {first_seed, first_seed + 1})
                    expected = {"HC1", "HC2", "HC3"} | {h + "+" + b for h in ["HC1", "HC2", "HC3"] for b in ["BL1", "BL2"]}
                    self.assertEqual({p["method"] for p in baseline}, expected)
                    self.assertEqual(set(metadata["source_sha256"]), set(executar.SOURCE_FILES))
                    parts = json.loads((folder / "ils-particoes.json").read_text(encoding="utf-8"))
                    self.assertEqual(len(parts), 6)
                    self.assertEqual({p["seed"] for p in parts}, {first_seed, first_seed + 1})
                    for part in parts:
                        labels, quality, _, _, _ = executar.run_ils_method(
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
                [sys.executable, str(executar.ROOT / "executar.py"),
                 "--semente", "12345", "--saida", str(output)],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("unrecognized arguments: --semente", result.stderr)
            self.assertFalse(output.exists())

    def test_skip_ils_keeps_both_local_searches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inputs = root / "instances"
            inputs.mkdir()
            (inputs / "exemplo").write_text("A B\nB C\nC A\n", encoding="utf-8")
            output = root / "results"
            result = subprocess.run(
                [sys.executable, str(executar.ROOT / "executar.py"),
                 "--instancias", str(inputs), "--saida", str(output),
                 "--repeticoes", "2", "--sem-ils"], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            folder, = output.iterdir()
            metadata = json.loads((folder / "ambiente.json").read_text(encoding="utf-8"))
            self.assertTrue(metadata["local_searches"])
            self.assertFalse(metadata["ils_enabled"])
            parts = json.loads((folder / "particoes.json").read_text(encoding="utf-8"))
            self.assertEqual(len(parts), 18)
            self.assertTrue(any(p["method"].endswith("+BL1") for p in parts))
            self.assertTrue(any(p["method"].endswith("+BL2") for p in parts))
            self.assertFalse(list(folder.glob("ils-*")))

    def test_constructor_only_disables_local_searches_and_ils(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inputs = root / "instances"
            inputs.mkdir()
            (inputs / "exemplo").write_text("A B\nB C\n", encoding="utf-8")
            output = root / "results"
            result = subprocess.run(
                [sys.executable, str(executar.ROOT / "executar.py"),
                 "--instancias", str(inputs), "--saida", str(output),
                 "--repeticoes", "2", "--sem-buscas-locais"], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            folder, = output.iterdir()
            metadata = json.loads((folder / "ambiente.json").read_text(encoding="utf-8"))
            self.assertFalse(metadata["local_searches"])
            self.assertFalse(metadata["ils_enabled"])
            parts = json.loads((folder / "particoes.json").read_text(encoding="utf-8"))
            self.assertEqual({p["method"] for p in parts}, {"HC1", "HC2", "HC3"})
            self.assertEqual(len(parts), 6)
            self.assertFalse(list(folder.glob("ils-*")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
