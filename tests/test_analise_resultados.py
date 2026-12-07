"""Separação entre medições e referências e integridade do corpus ampliado."""
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
import csv
import hashlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

import executar
import analisar_resultados as analisar
from heuristics_class_algorithm.smc import read_graph, UnsupportedWeightError

ROOT = Path(__file__).resolve().parents[1]


def read_csv(path):
    with path.open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def run_fixture(root, contents=None):
    inputs = root/'entradas'; inputs.mkdir()
    if contents is None:
        shutil.copyfile(ROOT/'instances/compiler', inputs/'compiler')
    else:
        for name, content in contents.items():
            (inputs/name).write_text(content, encoding='utf-8')
    args = ['executar.py', '--instancias', str(inputs), '--saida', str(root/'results'),
            '--repeticoes', '2', '--iteracoes', '2']
    with patch.object(sys, 'argv', args), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        executar.main()
    return executar.find_results_directory(root/'results')


class AnalysisSeparationChecks(unittest.TestCase):
    def test_analysis_adds_references_without_changing_raw_measurements(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = run_fixture(Path(tmp))
            before = {p.name: p.read_bytes() for p in folder.iterdir()}
            for name in ['execucoes.csv', 'resumo.csv', 'ils-execucoes.csv', 'ils-resumo.csv']:
                fields = set(read_csv(folder/name)[0])
                self.assertFalse(fields & {'reference', 'gap', 'hits', 'mean_gap', 'best_gap'})
            with redirect_stdout(io.StringIO()):
                analisar.analyze(folder)
                analisar.analyze_ils(folder)
            for name, data in before.items():
                self.assertEqual((folder/name).read_bytes(), data)
            compared = read_csv(folder/'ils-comparacoes.csv')
            self.assertEqual(len(compared), 6)
            self.assertEqual({float(r['reference']) for r in compared}, {1.50649})
            for r in compared:
                self.assertAlmostEqual(float(r['gap']), max(0,100*(1.50649-float(r['mq']))/1.50649))
            self.assertEqual(len(read_csv(folder/'ils-resumo-comparacoes.csv')), 3)

    def test_unknown_graph_with_benchmark_name_does_not_receive_ils_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = run_fixture(Path(tmp), {'compiler': 'A B\nB C\nC A\n'})
            with redirect_stdout(io.StringIO()):
                analisar.analyze_ils(folder)
            rows = read_csv(folder/'ils-comparacoes.csv')
            self.assertTrue(all(r['reference']==r['gap']==r['reference_hit']=='' for r in rows))

    def test_analysis_rejects_duplicate_ils_measurements(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = run_fixture(Path(tmp), {'tiny': 'A B\nB C\n'})
            path = folder/'ils-execucoes.csv'
            with path.open('a',encoding='utf-8') as f:
                f.write(path.read_text().splitlines()[1]+'\n')
            with self.assertRaisesRegex(ValueError, 'duplicada'):
                analisar.analyze_ils(folder)

    def test_old_ils_gap_columns_are_recalculated_and_missing_phase_is_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = run_fixture(Path(tmp))
            path = folder/'ils-execucoes.csv'; rows = read_csv(path)
            with path.open('w',newline='',encoding='utf-8') as f:
                writer=csv.DictWriter(f, fieldnames=[*rows[0], 'gap'])
                writer.writeheader();writer.writerows(dict(r,gap='99999') for r in rows)
            with redirect_stdout(io.StringIO()):
                analisar.analyze_ils(folder)
            self.assertTrue(all(float(r['gap']) != 99999 for r in read_csv(folder/'ils-comparacoes.csv')))
            for name in ['ils-execucoes.csv','ils-resumo.csv','ils-particoes.json','ils-ambiente.json']:
                (folder/name).unlink()
            analisar.analyze_ils(folder)

    def test_weighted_inputs_are_preserved_excluded_and_recorded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            folder=run_fixture(root, {'a': 'A B\n', 'b': 'A B 3\n'})
            self.assertEqual((root/'entradas/b').read_text(), 'A B 3\n')
            metadata=json.loads((folder/'ambiente.json').read_text())
            self.assertEqual([r['name'] for r in metadata['instances']], ['a'])
            self.assertEqual([r['name'] for r in metadata['excluded_instances']], ['b'])
            self.assertEqual(metadata['instance_selection']['executed_count'], 1)
            self.assertEqual(metadata['instance_selection']['excluded_count'], 1)
            self.assertEqual(len(read_csv(folder/'execucoes.csv')), 18)
            (root/'entradas/a').unlink()
            with patch.object(sys,'argv',['executar.py','--instancias',str(root/'entradas'),
                                          '--saida',str(root/'vazio')]), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    executar.main()
            self.assertEqual(caught.exception.code,2)
            self.assertFalse((root/'vazio').exists())

    def test_corpus_contains_124_documented_originals_and_preserved_pilot(self):
        provenance=json.loads((ROOT/'config/proveniencia.json').read_text())
        entries={r['name']:r for r in provenance['distributed_files']}
        paths={p.name:p for p in (ROOT/'instances').iterdir() if p.is_file()}
        self.assertEqual(len(paths),124)
        self.assertEqual(set(paths),set(entries))
        self.assertEqual({p.name for p in executar.select_instances(None)[3]},set(paths))
        compatible=weighted=0
        for name,path in paths.items():
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),entries[name]['sha256'])
            try:
                read_graph(path); compatible+=1
            except UnsupportedWeightError:
                weighted+=1
        self.assertEqual((compatible,weighted),(78,46))
        self.assertEqual(provenance['compatible_count'],compatible)
        self.assertEqual(provenance['weighted_count'],weighted)
        self.assertNotIn('aaa-fake-06',paths)
        self.assertFalse(any(p.suffix=='.odem' for p in paths.values()))


if __name__=='__main__':
    unittest.main()
