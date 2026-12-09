"""Confere o experimento de parâmetros contra o ILS usado pelo executor."""
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import csv
import hashlib
import io
import json
import random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import executar_parametros_ils as study
from algoritmos.ils import ils
from algoritmos.smc import Graph, adjacency, read_graph
from executar import construct

ROOT = Path(__file__).resolve().parents[1]


def run_cli(arguments):
    with patch.object(sys, 'argv', ['executar_parametros_ils.py', *arguments]), \
            redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        return study.main()


def read_rows(folder):
    with (folder/'ils-parametros-execucoes.csv').open(newline='', encoding='utf-8') as handle:
        return list(csv.DictReader(handle))


class ParameterStudyChecks(unittest.TestCase):
    def test_help_runs_with_current_module_layout(self):
        result = subprocess.run([sys.executable, str(ROOT/'executar_parametros_ils.py'), '--help'],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('--forcas', result.stdout)

    def test_checkpoints_partition_and_evaluations_match_core_ils(self):
        graph = Graph(tuple('ABCDEFGH'), ((0,1), (0,3), (1,2), (2,0), (2,4),
                                         (3,4), (4,3), (4,5), (5,6), (6,7), (7,5)))
        for seed in [7, 3027678080]:
            for strength in [2, 3]:
                for acceptance in study.ACCEPTANCES:
                    result = study.traced_ils(graph, seed, 500, strength, acceptance,
                                              None, adjacency(graph))
                    for budget in study.CHECKPOINTS:
                        rng = random.Random(seed)
                        start, _, _ = construct(graph, 'HC3', rng)
                        best, quality, stats, _ = ils(graph, start, rng, budget,
                                                       strength, acceptance)
                        with self.subTest(seed=seed, strength=strength,
                                          acceptance=acceptance, budget=budget):
                            self.assertEqual(result[2][budget], quality)
                            if budget == 500:
                                self.assertEqual(result[0], best)
                                self.assertEqual(result[1], quality)
                                self.assertEqual(result[6], stats['delta_evaluations'])
                    self.assertEqual(result[3:5], (None, None))

    def test_first_reference_hit_is_recorded_once(self):
        graph = Graph(tuple('ABCD'), ((0,1), (1,0), (2,3), (3,2)))
        initial, optimum = [0,0,0,0], [0,0,1,1]
        sequence = [(initial, 1.0, 1, []), (initial, 1.0, 1, []),
                    (optimum, 2.0, 1, []), (optimum, 2.0, 1, [])]
        with patch.object(study, 'construct', return_value=(initial, 1.0, 0)), \
                patch.object(study, 'incremental_local_search', side_effect=sequence):
            result = study.traced_ils(graph, 1, 3, 2, 'melhor', 2.0, adjacency(graph))
        self.assertEqual(result[3], 2)
        self.assertGreaterEqual(result[4], 0)
        self.assertLessEqual(result[4], result[5])
        with patch.object(study, 'construct', return_value=(optimum, 2.0, 0)), \
                patch.object(study, 'incremental_local_search', return_value=(optimum, 2.0, 0, [])):
            result = study.traced_ils(graph, 1, 0, 2, 'melhor', 2.0, adjacency(graph))
        self.assertEqual(result[3], 0)

    def test_cli_reproduces_measurements_and_records_sources_and_exclusions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inputs = root/'inputs'; inputs.mkdir()
            nested = inputs/'grupo á com espaços'; nested.mkdir()
            (nested/'compiler').write_bytes((ROOT/'instancias/pequenas/compiler').read_bytes())
            weighted = b'A B 3\n'
            (nested/'weighted').write_bytes(weighted)
            args = ['--instancias', str(inputs), '--repeticoes', '2', '--iteracoes', '50',
                    '--forcas', '2', '3', '--semente', '3027678080', '--saida', str(root/'out')]
            for _ in range(2):
                self.assertEqual(run_cli(args), 0)
            folders = sorted((root/'out').iterdir())
            self.assertEqual(len(folders), 2)
            first, second = map(read_rows, folders)
            self.assertEqual(len(first), 8)
            self.assertEqual([{k:v for k,v in row.items() if k not in {'hit_ms', 'total_ms'}}
                              for row in first],
                             [{k:v for k,v in row.items() if k not in {'hit_ms', 'total_ms'}}
                              for row in second])
            for seed in ['3027678080', '3027678081']:
                rows = [row for row in first if row['seed'] == seed]
                self.assertEqual(len(rows), 4)
                self.assertEqual(len({row['mq_I0'] for row in rows}), 1)
                self.assertTrue(all(row['mq'] == row['mq_I50'] for row in rows))
                self.assertTrue(all(row['mq_I100'] == row['mq_I200'] == row['mq_I500'] == ''
                                    for row in rows))
            self.assertTrue(all(row['reference'] == '1.50649' for row in first))
            metadata = json.loads((folders[0]/'ils-parametros-ambiente.json').read_text())
            self.assertEqual(metadata['instance_selection']['executed_count'], 1)
            self.assertEqual(metadata['instance_selection']['excluded_count'], 1)
            self.assertEqual(metadata['excluded_instances'][0]['name'], 'weighted')
            self.assertEqual(metadata['instances'][0]['path'], 'grupo á com espaços/compiler')
            self.assertEqual(metadata['excluded_instances'][0]['path'], 'grupo á com espaços/weighted')
            self.assertEqual((nested/'weighted').read_bytes(), weighted)
            for path in ['algoritmos/smc.py', 'algoritmos/ils.py', 'algoritmos/hc3.py',
                         'algoritmos/bl1.py', 'executar.py', 'analisar_resultados.py',
                         'executar_parametros_ils.py', 'config/proveniencia.json']:
                self.assertEqual(metadata['source_sha256'][path],
                                 hashlib.sha256((ROOT/path).read_bytes()).hexdigest())

    def test_unknown_graph_with_benchmark_name_has_no_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inputs = root/'inputs'; inputs.mkdir()
            (inputs/'compiler').write_text('A B\nB C\n')
            run_cli(['--instancias', str(inputs), '--repeticoes', '1', '--iteracoes', '0',
                     '--forcas', '2', '--aceitacoes', 'melhor', '--saida', str(root/'out')])
            row = read_rows(next((root/'out').iterdir()))[0]
            self.assertEqual(row['reference'], '')
            self.assertEqual(row['hit_iter'], '')
            self.assertEqual(row['hit_ms'], '')
            self.assertEqual(row['mq'], row['mq_I0'])

    def test_invalid_inputs_fail_before_creating_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inputs = root/'inputs'; inputs.mkdir()
            (inputs/'weighted').write_text('A B 3\n')
            cases = [['--repeticoes', '0'], ['--repeticoes', '-1'], ['--iteracoes', '-1'],
                     ['--forcas', '2', '2'], ['--aceitacoes', 'melhor', 'melhor'],
                     ['--instancias', str(inputs)], ['--instancias', str(root/'missing')]]
            for args in cases:
                with self.subTest(arguments=args), self.assertRaises(SystemExit) as caught:
                    run_cli([*args, '--saida', str(root/'out')])
                self.assertEqual(caught.exception.code, 2)
                self.assertFalse((root/'out').exists())


if __name__ == '__main__':
    unittest.main()
