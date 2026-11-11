"""Verifica isolamento das execuções, seleção dos resultados e lançador Windows."""
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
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

    @patch('executar.subprocess.run')
    @patch('executar.shutil.which',return_value='powershell.exe')
    @patch('executar.platform.system',return_value='Windows')
    def test_windows_forwards_arguments_and_exit_status(self,system,which,run):
        run.return_value=SimpleNamespace(returncode=7)
        result=executar.launch_windows(['-w','--nome','Busca HC3','--saida','D:\\Meus testes'])
        self.assertEqual(result,7)
        command=run.call_args.args[0]
        self.assertIn(str(executar.ROOT/'executar.ps1'),command)
        self.assertEqual(command[-4:],['--nome','Busca HC3','--saida','D:\\Meus testes'])
        self.assertNotIn('-w',command)
        self.assertEqual(run.call_args.kwargs['env']['SMC_PYTHON_EXECUTABLE'],sys.executable)

    @patch('executar.platform.system',return_value='Linux')
    def test_windows_launcher_rejected_on_linux(self,system):
        with self.assertRaisesRegex(ValueError,'Windows'):
            executar.launch_windows(['-w'])

    def test_cli_creates_separate_runs_and_records_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);inputs=root/'instances';inputs.mkdir()
            (inputs/'exemplo').write_text('A B\nB C\nC A\n',encoding='utf-8')
            base=root/'saidas'
            command=[sys.executable,str(executar.ROOT/'executar.py'),'--instancias',str(inputs),
                     '--saida',str(base),'--nome','Teste HC3','--repeticoes','2','--buscas-locais']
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
                self.assertTrue(all((folder/name).is_file() for name in RESULT_FILES))


if __name__=='__main__':
    unittest.main(verbosity=2)
