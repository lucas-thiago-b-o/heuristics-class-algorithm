"""Organização de pastas de execução, independente das heurísticas."""
from datetime import datetime
from pathlib import Path
import platform
import re
import unicodedata

ROOT = Path(__file__).resolve().parent
DEFAULT_RESULTS = ROOT / "results"
RESULT_FILES = ("execucoes.csv", "resumo.csv", "particoes.json", "ambiente.json")


def platform_prefix(system=None):
    system = platform.system() if system is None else system
    return {"Windows": "win", "Linux": "lnx", "Darwin": "mac"}.get(system, "other")


def name_for_path(name):
    if name is None:
        return ""
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    text = re.sub(r"[^A-Za-z0-9_-]+", "-", text).strip("-_")[:80]
    if not text:
        raise ValueError("--nome deve conter ao menos uma letra ou um número")
    return text


def create_run_directory(base=DEFAULT_RESULTS, name=None, *, now=None, system=None):
    """Reserva uma pasta nova; nunca reutiliza uma pasta de execução existente."""
    base = Path(base).expanduser().resolve()
    now = datetime.now().astimezone() if now is None else now
    label = name_for_path(name)
    stem = f"{platform_prefix(system)}_{now:%Y%m%d%H%M}"
    if label:
        stem += "_" + label
    base.mkdir(parents=True, exist_ok=True)
    number = 1
    while True:
        directory = base / (stem if number == 1 else f"{stem}_{number:02d}")
        try:
            directory.mkdir()
            return directory
        except FileExistsError:
            number += 1


def find_results_directory(path=DEFAULT_RESULTS):
    """Aceita uma execução explícita ou busca a mais recente, sem os arquivos publicados."""
    path = Path(path).expanduser().resolve()
    if all((path / name).is_file() for name in RESULT_FILES):
        return path
    if not path.is_dir():
        raise ValueError(f"Diretório de resultados inexistente: {path}")
    candidates = [d for d in path.iterdir() if d.is_dir()
                  and not d.name.startswith("resultados-")
                  and all((d / name).is_file() for name in RESULT_FILES)]
    if not candidates:
        raise ValueError(f"Nenhuma execução concluída encontrada em {path}. "
                         "Para analisar dados publicados em resultados-*, "
                         "informe a pasta da rodada em --resultados.")
    return max(candidates, key=lambda d: ((d / "ambiente.json").stat().st_mtime_ns, d.name))
