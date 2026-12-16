$ErrorActionPreference = 'Stop'
Push-Location (Join-Path $PSScriptRoot '..')
try {
    python -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw 'Unit tests failed' }
    python -c "import ast,pathlib; [ast.parse(p.read_text(encoding='utf-8')) for p in pathlib.Path('scripts').glob('*.py')]"
    if ($LASTEXITCODE -ne 0) { throw 'Syntax check failed' }
    Write-Host 'PASS: local tests' -ForegroundColor Green
} finally { Pop-Location }
