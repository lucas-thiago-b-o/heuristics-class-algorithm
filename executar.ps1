# Windows launcher. Python's -w option is removed to avoid recursive dispatch.
$ErrorActionPreference = "Stop"
$smcArguments = @($args | Where-Object { $_ -ne "-w" -and $_ -ne "--windows" })
$smcPython = $env:SMC_PYTHON_EXECUTABLE
$smcPythonArguments = @()

if (-not $smcPython) {
    $smcLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($smcLauncher) {
        $smcPython = $smcLauncher.Source
        $smcPythonArguments = @("-3")
    } else {
        $smcLauncher = Get-Command python3 -ErrorAction SilentlyContinue
        if (-not $smcLauncher) {
            $smcLauncher = Get-Command python -ErrorAction SilentlyContinue
        }
        if (-not $smcLauncher) {
            throw "Python nao encontrado. Instale Python e abra um novo terminal."
        }
        $smcPython = $smcLauncher.Source
    }
}

& $smcPython @smcPythonArguments (Join-Path $PSScriptRoot "executar.py") @smcArguments
exit $LASTEXITCODE
