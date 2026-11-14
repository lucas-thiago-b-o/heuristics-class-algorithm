"""Verifica isolamento das execuções, seleção dos resultados e lançador Windows."""
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from contextlib import redirect_stdout
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import executar
from resultados import create_run_directory, find_results_directory, RESULT_FILES


class OutputChecks(unittest.TestCase):
    def test_platform_names_and_custom_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)/'outro diretorio'
            now=datetime(2026,11,11,19,2)
            for system,prefix in [('Linux','lnx'),('Windows','win')]:
                result=create_run_directory(base,now=now,system=system)
                self.assertEqual(result,base/f'{prefix}_202611111902')
                self.assertTrue(result.is_dir())

    def test_repeated_runs_never_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            now=datetime(2026,11,11,19,2)
            first=create_run_directory(tmp,'Busca São / HC3',now=now,system='Linux')
            (first/'sentinela').write_text('preservar')
            second=create_run_directory(tmp,'Busca São / HC3',now=now,system='Linux')
            self.assertEqual(first.name,'lnx_202611111902_Busca-Sao-HC3')
            self.assertEqual(second.name,first.name+'_02')
            self.assertEqual((first/'sentinela').read_text(),'preservar')

    def test_invalid_name_does_not_create_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)/'novo'
            with self.assertRaises(ValueError): create_run_directory(base,'... /')
            self.assertFalse(base.exists())

    def test_latest_completed_run_and_explicit_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            old=base/'lnx_202611111902';new=base/'lnx_202611111903'
            for directory in [old,new]:
                directory.mkdir()
                for name in RESULT_FILES: (directory/name).write_text('{}')
            os.utime(old/'ambiente.json',ns=(1000000000,1000000000))
            os.utime(new/'ambiente.json',ns=(2000000000,2000000000))
            incomplete=base/'lnx_202611111904';incomplete.mkdir()
            (incomplete/'execucoes.csv').write_text('')
            self.assertEqual(find_results_directory(base),new)
            self.assertEqual(find_results_directory(old),old)

    def test_empty_results_has_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,'Nenhuma execução concluída'):
                find_results_directory(tmp)

    def test_published_results_require_explicit_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            local=base/'lnx_202611141200'
            archive=base/'resultados-semente-automatica-20261113'
            for directory,mtime in [(local,1000000000),(archive,2000000000)]:
                directory.mkdir()
                for name in RESULT_FILES: (directory/name).write_text('{}')
                os.utime(directory/'ambiente.json',ns=(mtime,mtime))
            self.assertEqual(find_results_directory(base),local)
            self.assertEqual(find_results_directory(archive),archive)
            for file in local.iterdir(): file.unlink()
            local.rmdir()
            with self.assertRaisesRegex(ValueError,'informe a pasta da rodada em --resultados'):
                find_results_directory(base)

    @patch('executar.subprocess.run')
    @patch('executar.shutil.which',return_value='powershell.exe')
    @patch('executar.platform.system',return_value='Windows')
    def test_windows_forwards_arguments_and_exit_status(self,system,which,run):
        run.return_value=SimpleNamespace(returncode=7)
        forwarded=['--nome','Busca HC3','--saida','D:\\Meus testes',
                   '--instancias','2','D:\\Minhas instancias']
        result=executar.launch_windows(['-w',*forwarded])
        self.assertEqual(result,7)
        command=run.call_args.args[0]
        self.assertIn(str(executar.ROOT/'executar.ps1'),command)
        self.assertEqual(command[-len(forwarded):],forwarded)
        self.assertNotIn('-w',command)
        self.assertEqual(run.call_args.kwargs['env']['SMC_PYTHON_EXECUTABLE'],sys.executable)

    @patch('executar.platform.system',return_value='Linux')
    def test_windows_launcher_rejected_on_linux(self,system):
        with self.assertRaisesRegex(ValueError,'Windows'):
            executar.launch_windows(['-w'])

    def test_cli_creates_separate_runs_and_searches_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);inputs=root/'instances';inputs.mkdir()
            (inputs/'exemplo').write_text('A B\nB C\nC A\n',encoding='utf-8')
            base=root/'saidas'
            command=[sys.executable,str(executar.ROOT/'executar.py'),'--instancias',str(inputs),
                     '--saida',str(base),'--nome','Teste HC3','--repeticoes','2']
            for _ in range(2):
                run=subprocess.run(command,text=True,capture_output=True)
                self.assertEqual(run.returncode,0,run.stdout+run.stderr)
                self.assertIn('18 medições gravadas',run.stdout)
            folders=sorted(base.iterdir())
            self.assertEqual(len(folders),2)
            for folder in folders:
                metadata=json.loads((folder/'ambiente.json').read_text(encoding='utf-8'))
                self.assertEqual(metadata['run_name'],'Teste HC3')
                self.assertEqual(metadata['run_id'],folder.name)
                self.assertEqual(metadata['output_base'],str(base.resolve()))
                self.assertTrue(metadata['local_searches'])
                self.assertEqual(metadata['seed_source'],'automatic')
                self.assertGreaterEqual(metadata['first_seed'],0)
                self.assertLess(metadata['first_seed'],2**32)
                self.assertTrue(all((folder/name).is_file() for name in RESULT_FILES))
                partitions=json.loads((folder/'particoes.json').read_text(encoding='utf-8'))
                expected={'HC1','HC2','HC3'}|{h+'+'+bl for h in ['HC1','HC2','HC3'] for bl in ['BL1','BL2']}
                self.assertEqual({r['method'] for r in partitions},expected)

    def test_cli_can_disable_searches_and_rejects_removed_option(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);inputs=root/'instances';inputs.mkdir()
            (inputs/'exemplo').write_text('A B\nB C\nC A\n',encoding='utf-8')
            base=root/'saidas'
            command=[sys.executable,str(executar.ROOT/'executar.py'),'--instancias',str(inputs),
                     '--saida',str(base),'--repeticoes','2']
            result=subprocess.run(command+['--sem-buscas-locais'],text=True,capture_output=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('6 medições gravadas',result.stdout)
            folder=find_results_directory(base)
            metadata=json.loads((folder/'ambiente.json').read_text(encoding='utf-8'))
            self.assertFalse(metadata['local_searches'])
            rows=json.loads((folder/'particoes.json').read_text(encoding='utf-8'))
            self.assertFalse(any('+' in r['method'] for r in rows))
            for removed in [['--buscas-locais'],['--semente','1000']]:
                with self.subTest(removed=removed):
                    result=subprocess.run(command+removed,text=True,capture_output=True)
                    self.assertEqual(result.returncode,2)
                    self.assertIn('unrecognized arguments: '+removed[0],result.stderr)
            self.assertEqual(len(list(base.iterdir())),1)

    def test_cli_records_and_uses_a_generated_seed_for_each_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);inputs=root/'instances';inputs.mkdir()
            (inputs/'exemplo').write_text('A B\nB C\nC A\nD E\n',encoding='utf-8')
            base=root/'saidas'
            arguments=['--instancias',str(inputs),'--saida',str(base),'--repeticoes','2']
            folders=[]
            for seed in [3141592653,2718281828]:
                with patch('sys.argv',['executar.py',*arguments]), \
                     patch('executar.secrets.randbits',return_value=seed) as draw, \
                     redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(executar.main(),0)
                draw.assert_called_once_with(32)
                self.assertIn(f'Semente inicial: {seed}',output.getvalue())
                folder=find_results_directory(base);folders.append(folder)
                metadata=json.loads((folder/'ambiente.json').read_text(encoding='utf-8'))
                self.assertEqual(metadata['first_seed'],seed)
                self.assertEqual(metadata['seed_source'],'automatic')
                rows=json.loads((folder/'particoes.json').read_text(encoding='utf-8'))
                self.assertEqual(len(rows),18)
                self.assertEqual({r['seed'] for r in rows},{seed,seed+1})
                for value in [seed,seed+1]:
                    self.assertEqual(sum(r['seed']==value for r in rows),9)
            self.assertNotEqual(folders[0],folders[1])


if __name__=='__main__':
    unittest.main(verbosity=2)
