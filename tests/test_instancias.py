"""Verifica seleção de arquivos e análise de rodadas com dimensões variáveis."""
from contextlib import redirect_stdout
from pathlib import Path
import csv
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import analisar_resultados as analisar
import executar
from executar import find_results_directory

CODE = Path(__file__).resolve().parents[1]


class InstanceChecks(unittest.TestCase):
    def test_selection_accepts_count_path_both_or_neither(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);custom=root/'pasta com espaços';custom.mkdir()
            standard=root/'instancias';standard.mkdir()
            for directory in [root,custom]:
                for name in ['b','A','c.txt']:
                    (directory/name).write_text('A B\n',encoding='utf-8')
                for name in ['README.txt','SHA256SUMS','executar.py','dados.json','.oculto']:
                    (directory/name).write_text('não é uma instância',encoding='utf-8')
            for name in ['i_c','i_b','i_a']:
                (standard/name).write_text('A B\n',encoding='utf-8')
            cases=[([],standard,None,['i_a','i_b','i_c']),
                   ([''],standard,None,['i_a','i_b','i_c']),
                   (['2'],standard,2,['i_a','i_b']),
                   (['1'],standard,1,['i_a']),
                   (['2',''],standard,2,['i_a','i_b']),
                   ([str(custom)],custom,None,['A','b','c.txt']),
                   (['2',str(custom)],custom,2,['A','b']),
                   (['20',str(custom)],custom,20,['A','b','c.txt']),
                   (None,standard,None,['i_a','i_b','i_c'])]
            with patch('executar.ROOT',root):
                for arguments,directory,limit,names in cases:
                    with self.subTest(arguments=arguments):
                        selected,requested,available,files=executar.select_instances(arguments)
                        self.assertEqual(selected,directory.resolve())
                        self.assertEqual(requested,limit)
                        self.assertEqual(available,3)
                        self.assertEqual([f.name for f in files],names)

    def test_default_selection_uses_instancias_even_if_root_contains_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);standard=root/'instancias';standard.mkdir()
            (root/'executar.py').write_text('documentação e código',encoding='utf-8')
            for name in ['c','b','a']:
                (standard/name).write_text('A B\n',encoding='utf-8')
            with patch('executar.ROOT',root):
                for values,expected in [(None,['a','b','c']),([],['a','b','c']),
                                        ([''],['a','b','c']),(['2'],['a','b']),
                                        (['2',''],['a','b'])]:
                    with self.subTest(values=values):
                        directory,_,available,files=executar.select_instances(values)
                        self.assertEqual(directory,standard.resolve())
                        self.assertEqual(available,3)
                        self.assertEqual([f.name for f in files],expected)
                # Um caminho explícito agora inclui suas subpastas.
                self.assertEqual([f.name for f in executar.select_instances([str(root)])[3]],
                                 ['a','b','c'])
                (root/'entrada-raiz').write_text('A B\n',encoding='utf-8')
                for name in ['a','b','c']:
                    (standard/name).unlink()
                for values in [None,[],[''],['2'],['2','']]:
                    with self.subTest(values=values), self.assertRaises(ValueError):
                        executar.select_instances(values)
                self.assertEqual([f.name for f in executar.select_instances([str(root)])[3]],['entrada-raiz'])

    def test_recursive_selection_filters_support_files_and_sorts_names_globally(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for relative in ['pequenas/Z.mdg','médias/a','muito grandes/b.edges',
                             'médias/README.txt','pequenas/.oculto','grandes/.cache/x']:
                path=root/relative
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text('A B\n',encoding='utf-8')
            _,limit,available,files=executar.select_instances(['2',str(root)])
            self.assertEqual(limit,2)
            self.assertEqual(available,3)
            self.assertEqual([f.relative_to(root).as_posix() for f in files],
                             ['médias/a','muito grandes/b.edges'])
            self.assertEqual([f.name for f in executar.select_instances([str(root/'pequenas')])[3]],
                             ['Z.mdg'])

    def test_recursive_selection_rejects_duplicate_names_before_limiting(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for group in ['pequenas','médias']:
                (root/group).mkdir()
                (root/group/'grafo').write_text('A B\n',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'duplicado'):
                executar.select_instances(['1',str(root)])

    def test_cli_accepts_a_quoted_empty_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture=Path(tmp)/'projeto';fixture.mkdir()
            for name in executar.SOURCE_FILES:
                (fixture/name).parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(CODE/name,fixture/name)
            for group,name in [('pequenas','b'),('médias','a'),('muito grandes','c')]:
                directory=fixture/'instancias'/group
                directory.mkdir(parents=True)
                (directory/name).write_text('A B\nB C\n',encoding='utf-8')
            base=Path(tmp)/'results'
            result=subprocess.run([sys.executable,str(fixture/'executar.py'),'--instancias','2','',
                                   '--repeticoes','2','--iteracoes','1','--saida',str(base)],text=True,capture_output=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            folder=find_results_directory(base)
            metadata=json.loads((folder/'ambiente.json').read_text(encoding='utf-8'))
            self.assertEqual([r['name'] for r in metadata['instances']],['a','b'])
            self.assertEqual([r['path'] for r in metadata['instances']],['médias/a','pequenas/b'])
            self.assertEqual(metadata['instance_selection']['directory'],str(fixture/'instancias'))
            rows=json.loads((folder/'particoes.json').read_text(encoding='utf-8'))
            self.assertEqual(len(rows),36)
            self.assertTrue((folder/'ils-execucoes.csv').is_file())
            self.assertFalse((fixture/'config').exists())
            self.assertFalse((fixture/'analisar_resultados.py').exists())

    def test_selection_rejects_invalid_counts_paths_and_empty_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);empty=root/'vazio';empty.mkdir()
            file=root/'arquivo';file.write_text('A B\n')
            with patch('executar.ROOT',root):
                for arguments in [['0'],['-1'],['pasta','2'],['1','2','3'],
                                  [str(root/'ausente')],[str(empty)],[str(file)]]:
                    with self.subTest(arguments=arguments):
                        with self.assertRaises((ValueError,OSError)):
                            executar.select_instances(arguments)

    def test_cli_runs_all_four_forms_and_records_the_actual_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);custom=root/'outra pasta';custom.mkdir()
            standard=root/'instancias';standard.mkdir()
            for name in ['i_c','i_b','i_a']:
                (standard/name).write_text('A B\nB C\n',encoding='utf-8')
            for directory in [root,custom]:
                for name in ['B','A','c.txt']:
                    (directory/name).write_text('A B\nB C\n',encoding='utf-8')
            for name in executar.SOURCE_FILES:
                (root/name).parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(CODE/name,root/name)
            base=root/'results'
            cases=[([],standard,['i_a','i_b','i_c']),(['2'],standard,['i_a','i_b']),
                   (['1'],standard,['i_a']),
                   ([str(custom)],custom,['A','B','c.txt']),
                   (['2',str(custom)],custom,['A','B'])]
            for arguments,directory,names in cases:
                with self.subTest(arguments=arguments), patch('executar.ROOT',root), \
                     patch('sys.argv',['executar.py','--instancias',*arguments,
                                       '--repeticoes','2','--sem-ils','--saida',str(base)]), \
                     redirect_stdout(io.StringIO()):
                    self.assertEqual(executar.main(),0)
                folder=find_results_directory(base)
                metadata=json.loads((folder/'ambiente.json').read_text(encoding='utf-8'))
                self.assertEqual([r['name'] for r in metadata['instances']],names)
                self.assertEqual(metadata['instance_selection']['directory'],str(directory.resolve()))
                self.assertEqual(metadata['instance_selection']['selected_count'],len(names))
                rows=json.loads((folder/'particoes.json').read_text(encoding='utf-8'))
                self.assertEqual(len(rows),len(names)*2*9)
                self.assertEqual({r['instance'] for r in rows},set(names))

    def test_invalid_selection_does_not_create_an_output_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)/'results'
            result=subprocess.run([sys.executable,str(CODE/'executar.py'),'--instancias','0',
                                   '--saida',str(base)],text=True,capture_output=True)
            self.assertEqual(result.returncode,2)
            self.assertIn('maior que zero',result.stderr)
            self.assertFalse(base.exists())

    def test_analysis_accepts_custom_subset_and_repetition_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);inputs=root/'entradas';inputs.mkdir();base=root/'results'
            # Mesmo nome de um benchmark, mas outro grafo: não atribuir sua referência.
            (inputs/'compiler').write_text('A B\nB C\nC A\n',encoding='utf-8')
            (inputs/'z.txt').write_text('A B\nB C\n',encoding='utf-8')
            (inputs/'zz.txt').write_text('A B\n',encoding='utf-8')
            run=subprocess.run([sys.executable,str(CODE/'executar.py'),'--instancias','2',
                                str(inputs),'--repeticoes','3','--saida',str(base)],
                               text=True,capture_output=True)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            run=subprocess.run([sys.executable,str(CODE/'analisar_resultados.py'),'--resultados',str(base)],
                               text=True,capture_output=True)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertIn('54 registros; 36 pares',run.stdout)
            folder=find_results_directory(base)
            with (folder/'resumo-buscas.csv').open(encoding='utf-8',newline='') as f:
                summary=list(csv.DictReader(f))
            self.assertEqual(len(summary),12)
            self.assertTrue(all(r['best_gap']==r['reference_hits']=='' for r in summary))
            indicators=json.loads((folder/'indicadores.json').read_text())
            for method in ['HC1','HC2','HC3']:
                self.assertEqual(sum(indicators[method][key] for key in ['BL1','BL2','ties']),2)

    def test_reference_requires_both_benchmark_name_and_hash(self):
        content=(CODE/'instancias/pequenas/compiler').read_bytes()
        metadata={'instances':[{'name':'compiler','sha256':hashlib.sha256(content).hexdigest()},
                               {'name':'custom','sha256':hashlib.sha256(content).hexdigest()}]}
        self.assertEqual(analisar.references_for(metadata),{'compiler':1.50649})
        metadata['instances'][0]['sha256']='0'*64
        self.assertEqual(analisar.references_for(metadata),{})


if __name__=='__main__':
    unittest.main(verbosity=2)
