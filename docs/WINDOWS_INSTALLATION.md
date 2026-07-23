# Windows Installation Guide

Complete guide for installing AI Assistant on Windows.

## Quick Install (PowerShell)

**Recommended for Windows users:**

```powershell
# Open PowerShell as Administrator
# Navigate to ai-assistant directory
cd path\to\ai-assistant

# Run installer
powershell -ExecutionPolicy Bypass -File install.ps1
```

The installer will:
- ✅ Check Python version
- ✅ Create virtual environment
- ✅ Install dependencies
- ✅ Configure the app
- ✅ Run setup wizard

---

## Manual Installation (Step-by-Step)

### Prerequisites

1. **Python 3.10 or higher**
   - Download: https://www.python.org/downloads/
   - ⚠️ **IMPORTANT**: Check "Add Python to PATH" during installation

2. **Git for Windows**
   - Download: https://git-scm.com/download/win
   - Includes Git Bash

3. **PowerShell 5.1+** (Built into Windows 10/11)

### Step 1: Clone Repository

```powershell
git clone https://github.com/YOUR_USERNAME/ai-assistant.git
cd ai-assistant
```

### Step 2: Create Virtual Environment

```powershell
python -m venv venv
```

### Step 3: Activate Virtual Environment

```powershell
# PowerShell
.\venv\Scripts\Activate.ps1

# Or using Command Prompt
.\venv\Scripts\activate.bat

# Or using Git Bash
source venv/Scripts/activate
```

### Step 4: Install Dependencies

```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 5: Install Package

```powershell
pip install -e .
```

### Step 6: Install Optional Components

**Playwright (Browser Automation):**
```powershell
playwright install chromium
```

**Ollama (Local Models):**
1. Download: https://ollama.ai/download/windows
2. Install Ollama
3. Run: `ollama pull hermes-3-llama-3.1-8b`

### Step 7: Configure

**Option A: Setup Wizard (Recommended)**
```powershell
ai-assistant setup
```

**Option B: Manual Configuration**
```powershell
# Set environment variables
$env:OMNIROUTE_API_KEY = "your-key-here"
$env:OPENROUTER_API_KEY = "your-key-here"
$env:ANTHROPIC_API_KEY = "your-key-here"
$env:OPENAI_API_KEY = "your-key-here"

# Or create .env file
notepad .env
```

Add to `.env`:
```
OMNIROUTE_API_KEY=your-key-here
OPENROUTER_API_KEY=your-key-here
ANTHROPIC_API_KEY=your-key-here
OPENAI_API_KEY=your-key-here
```

### Step 8: Verify Installation

```powershell
# Check version
ai-assistant version

# Check status
ai-assistant status

# List models
ai-assistant models list
```

---

## Windows-Specific Notes

### 1. **PowerShell Execution Policy**

If you get execution policy errors:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### 2. **Path Issues**

If `ai-assistant` command not found:
```powershell
# Add to PATH manually
$env:Path += ";$PWD\venv\Scripts"

# Or use full path
python -m src.cli.main start
```

### 3. **Shell Commands in Code Agent**

Some bash commands won't work on Windows. The Code Agent will:
- ✅ Use Windows alternatives when available
- ⚠️ Warn about unsupported commands
- ✅ Work with Git Bash installed

**Supported:**
- Git commands (via Git for Windows)
- Python scripts
- npm/pip commands
- Most file operations

**Not Supported:**
- Native bash scripts
- Unix-specific commands (grep, sed, awk)
- Some shell utilities

### 4. **Browser Agent**

Playwright works perfectly on Windows:
```powershell
# No special configuration needed
ai-assistant start
/browse
/open https://example.com
/screenshot
```

### 5. **Virtual Environment Activation**

**Always activate before using:**

PowerShell:
```powershell
.\venv\Scripts\Activate.ps1
```

Command Prompt:
```cmd
.\venv\Scripts\activate.bat
```

Git Bash:
```bash
source venv/Scripts/activate
```

---

## Troubleshooting

### Python Not Found

```powershell
# Check if Python installed
python --version

# If not found, reinstall Python:
# 1. Download from python.org
# 2. Check "Add to PATH"
# 3. Restart PowerShell
```

### pip Not Found

```powershell
python -m pip --version
python -m ensurepip --default-pip
```

### Permission Denied

```powershell
# Run PowerShell as Administrator
# Right-click → "Run as Administrator"
```

### Virtual Environment Issues

```powershell
# Remove old venv
Remove-Item -Recurse -Force venv

# Create new
python -m venv venv

# Try different activation
.\venv\Scripts\activate.bat  # Command Prompt
```

### Module Not Found

```powershell
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

### Ollama Connection Failed

```powershell
# Check Ollama running
curl http://localhost:11434/api/tags

# Start Ollama (runs in system tray)
# Or restart Ollama service
```

### Browser Agent Fails

```powershell
# Reinstall Playwright
pip install playwright --force-reinstall
playwright install chromium
```

---

## Windows Terminal (Recommended)

For best experience, use **Windows Terminal**:

1. Install from Microsoft Store: "Windows Terminal"
2. Better colors and formatting
3. Multiple tabs support
4. Better font rendering

Configure Windows Terminal:
```json
{
  "profiles": {
    "list": [
      {
        "name": "AI Assistant",
        "commandline": "powershell -NoExit -Command \"cd C:\\path\\to\\ai-assistant; .\\venv\\Scripts\\Activate.ps1; ai-assistant start\""
      }
    ]
  }
}
```

---

## Creating Desktop Shortcut

**Create `AI-Assistant.bat`:**
```batch
@echo off
cd /d "C:\path\to\ai-assistant"
call venv\Scripts\activate.bat
ai-assistant start
pause
```

Right-click → "Create shortcut" → Move to Desktop

---

## Uninstallation

```powershell
# Deactivate virtual environment
deactivate

# Remove directory
cd ..
Remove-Item -Recurse -Force ai-assistant

# Remove Ollama (if installed)
# Uninstall from Windows Settings → Apps
```

---

## WSL2 Alternative (Advanced)

For full Linux compatibility, use **WSL2 (Windows Subsystem for Linux)**:

```powershell
# Install WSL2
wsl --install

# Open Ubuntu
wsl

# Follow Linux installation guide
git clone https://github.com/YOUR_USERNAME/ai-assistant.git
cd ai-assistant
./install.sh
```

**Benefits:**
- Full bash support
- Better shell compatibility
- Native Unix tools
- Still runs on Windows!

---

## Next Steps

After installation:

1. **Read the User Guide**: `docs/USER_GUIDE.md`
2. **Try Quick Start**: `QUICKSTART.md`
3. **Configure providers**: `ai-assistant setup`
4. **Start coding**: `ai-assistant start`

---

## Support

- 📖 Documentation: `docs/`
- ❓ FAQ: `docs/FAQ.md`
- 🐛 Issues: GitHub Issues
- 💬 Discussions: GitHub Discussions

---

**Windows installation complete! Happy coding! 🚀**
