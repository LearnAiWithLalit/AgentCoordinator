# AI Assistant Installer for Windows (PowerShell)
# Run: powershell -ExecutionPolicy Bypass -File install.ps1

Write-Host "🤖 AI Assistant Installer (Windows)" -ForegroundColor Cyan
Write-Host "====================================" -ForegroundColor Cyan
Write-Host ""

# Check Python version
Write-Host "Checking Python version..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1 | Out-String
    if ($pythonVersion -match "Python (\d+\.\d+)") {
        $version = $matches[1]
        if ([version]$version -lt [version]"3.10") {
            Write-Host "❌ Python 3.10+ required. Current: $version" -ForegroundColor Red
            exit 1
        }
        Write-Host "✓ Python $version" -ForegroundColor Green
    }
} catch {
    Write-Host "❌ Python not found. Install from: https://www.python.org/" -ForegroundColor Red
    exit 1
}

# Create virtual environment
Write-Host ""
Write-Host "Creating virtual environment..." -ForegroundColor Yellow
python -m venv venv
if ($?) {
    Write-Host "✓ Virtual environment created" -ForegroundColor Green
} else {
    Write-Host "❌ Failed to create virtual environment" -ForegroundColor Red
    exit 1
}

# Activate virtual environment
Write-Host ""
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& ".\venv\Scripts\Activate.ps1"

# Upgrade pip
Write-Host ""
Write-Host "Upgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip --quiet

# Install dependencies
Write-Host ""
Write-Host "Installing dependencies..." -ForegroundColor Yellow
Write-Host "(This may take a few minutes)" -ForegroundColor Gray
pip install -r requirements.txt --quiet
if ($?) {
    Write-Host "✓ Dependencies installed" -ForegroundColor Green
} else {
    Write-Host "❌ Failed to install dependencies" -ForegroundColor Red
    exit 1
}

# Install Playwright (optional)
Write-Host ""
$installPlaywright = Read-Host "Install Playwright for browser automation? (y/n)"
if ($installPlaywright -eq "y" -or $installPlaywright -eq "Y") {
    Write-Host "Installing Playwright..." -ForegroundColor Yellow
    playwright install chromium
    if ($?) {
        Write-Host "✓ Playwright installed" -ForegroundColor Green
    }
}

# Install Ollama (optional)
Write-Host ""
$installOllama = Read-Host "Install Ollama for local models? (y/n)"
if ($installOllama -eq "y" -or $installOllama -eq "Y") {
    Write-Host ""
    Write-Host "Please install Ollama manually:" -ForegroundColor Yellow
    Write-Host "1. Visit: https://ollama.ai/download/windows" -ForegroundColor Cyan
    Write-Host "2. Download and install Ollama" -ForegroundColor Cyan
    Write-Host "3. Run: ollama pull hermes-3-llama-3.1-8b" -ForegroundColor Cyan
    Write-Host ""
    Pause
}

# Install package
Write-Host ""
Write-Host "Installing ai-assistant package..." -ForegroundColor Yellow
pip install -e . --quiet
if ($?) {
    Write-Host "✓ Package installed" -ForegroundColor Green
} else {
    Write-Host "❌ Failed to install package" -ForegroundColor Red
    exit 1
}

# Run setup wizard
Write-Host ""
Write-Host "Running setup wizard..." -ForegroundColor Yellow
ai-assistant setup

# Success message
Write-Host ""
Write-Host "🎉 Installation complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Quick start:" -ForegroundColor Cyan
Write-Host "  1. Activate virtual environment:" -ForegroundColor White
Write-Host "     .\venv\Scripts\Activate.ps1" -ForegroundColor Gray
Write-Host ""
Write-Host "  2. Start the assistant:" -ForegroundColor White
Write-Host "     ai-assistant start" -ForegroundColor Gray
Write-Host ""
Write-Host "Documentation: docs/USER_GUIDE.md" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press any key to exit..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
