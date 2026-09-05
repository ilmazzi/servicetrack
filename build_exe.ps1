$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $ProjectRoot "venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw "Virtual environment non trovato: $Python"
}

Push-Location $ProjectRoot
try {
    & $Python -m pip install --upgrade pyinstaller

    & $Python -m PyInstaller `
        --noconfirm `
        --clean `
        --windowed `
        --name "ServiceTrack" `
        "main.py"

    $InnoCompilerPaths = @(
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
    )
    $InnoCompiler = $InnoCompilerPaths | Where-Object { Test-Path $_ } | Select-Object -First 1

    if ($InnoCompiler) {
        & $InnoCompiler (Join-Path $ProjectRoot "installer.iss")
    }
    else {
        Write-Host ""
        Write-Host "Inno Setup non trovato: installer non creato."
        Write-Host "Installa Inno Setup 6 e rilancia questo script per generare il setup."
    }

    Write-Host ""
    Write-Host "Build completata."
    Write-Host "Cartella portabile:"
    Write-Host (Join-Path $ProjectRoot "dist\ServiceTrack")
    Write-Host "Installer, se Inno Setup e' installato:"
    Write-Host (Join-Path $ProjectRoot "installer\ServiceTrackSetup.exe")
}
finally {
    Pop-Location
}
