# Safe Installation & Uninstallation Guide

## 🛡️ Safe Installation Process

The AI Assistant installer is designed to be safe and non-destructive:

### What the Installer Does:
✅ Creates isolated virtual environment (doesn't touch system Python)  
✅ Installs packages only in venv (not system-wide)  
✅ Doesn't modify system files  
✅ Doesn't require sudo/root  
✅ Can be completely removed  

### What the Installer Does NOT Do:
❌ Doesn't modify system Python  
❌ Doesn't install system packages  
❌ Doesn't change PATH permanently  
❌ Doesn't modify other projects  
❌ Doesn't delete user data  

---

## 🔄 If Something is Already Running

### Safe to Install When:
✅ Another Python project is active  
✅ Other virtual environments exist  
✅ System Python is in use  
✅ Other AI tools are installed  

### The Virtual Environment Isolates:
- Python packages (no conflicts)
- Dependencies (separate from system)
- Configuration (project-specific)
- Data (stored separately)

### Example Scenario:
```bash
# Project A running
cd /project-a
source venv/bin/activate
python app.py &  # Running in background

# Install Project B (AI Assistant) - SAFE!
cd /path/to/ai-assistant
./install.sh  # Creates separate venv
# No conflicts with Project A
```

---

## 🗑️ Safe Uninstallation

### Quick Uninstall:
```bash
cd ai-assistant
./uninstall.sh
```

### What Gets Removed:
1. **Virtual environment** (`venv/`) - Safe to remove
2. **Python package** - Only from this venv
3. **Build artifacts** - Temporary files
4. **Test artifacts** - Test caches

### What Stays (Unless You Choose Otherwise):
1. **Source code** - Your downloaded files
2. **Configuration** - API keys, settings
3. **User data** - Conversations, memory
4. **Ollama models** - Downloaded AI models

---

## 🔧 Manual Uninstall (If Script Fails)

If `uninstall.sh` doesn't work, manual steps:

```bash
cd ai-assistant

# 1. Deactivate venv (if active)
deactivate

# 2. Remove virtual environment
rm -rf venv/

# 3. Clean Python artifacts
rm -rf build/ dist/ *.egg-info
find . -type d -name "__pycache__" -exec rm -rf {} +
find . -type f -name "*.pyc" -delete

# 4. Optional: Remove user data
rm -rf ~/.config/ai-assistant
rm -rf ~/.local/share/ai-assistant

# 5. Remove source code
cd ..
rm -rf ai-assistant/
```

---

## ⚠️ Important Safety Notes

### 1. Virtual Environment Isolation
```bash
# When you activate a venv:
source venv/bin/activate
# Your prompt changes to: (venv) user@host

# Everything installed now goes to venv, not system
pip install something  # → venv/lib/python3.x/site-packages/

# To exit venv:
deactivate
# Now you're back to system Python
```

### 2. Multiple Projects Can Coexist
```bash
/home/user/
  ├── project-a/
  │   └── venv/  # Separate environment
  ├── project-b/
  │   └── venv/  # Separate environment
  └── ai-assistant/
      └── venv/  # Separate environment
# All can run simultaneously!
```

### 3. No System Changes
```bash
# The installer NEVER does:
sudo pip install ...        # ❌ NO
pip install --global ...    # ❌ NO
apt-get install ...         # ❌ NO
yum install ...             # ❌ NO

# It ONLY does:
python -m venv venv         # ✓ Local venv
pip install -e .            # ✓ Inside venv
```

---

## 🔍 Check What's Running

### Before Installation:
```bash
# Check if any venv is active
echo $VIRTUAL_ENV
# Empty = no venv active

# Check Python location
which python3
# Should show: /usr/bin/python3 (system)

# Check what's running
ps aux | grep python
```

### After Installation:
```bash
# Activate AI Assistant venv
source ai-assistant/venv/bin/activate

# Check Python location now
which python
# Shows: /path/to/ai-assistant/venv/bin/python

# Isolated from system!
```

---

## 🚨 Troubleshooting Installation Issues

### Issue 1: "venv already exists"
```bash
# Safe solution:
cd ai-assistant
rm -rf venv
./install.sh
```

### Issue 2: "Permission denied"
```bash
# DON'T use sudo!
# Instead, check ownership:
ls -la ai-assistant/
# Should be owned by your user

# Fix if needed:
sudo chown -R $USER:$USER ai-assistant/
```

### Issue 3: "Another venv is active"
```bash
# Deactivate first:
deactivate
# Then run installer:
./install.sh
```

### Issue 4: "Port already in use"
```bash
# AI Assistant doesn't run a server by default
# If Ollama conflict:
killall ollama
# Or use different port in config
```

---

## ✅ Installation Safety Checklist

Before installing:
- [ ] Not running as root/sudo
- [ ] Have Python 3.10+ installed
- [ ] Have 2GB free disk space
- [ ] No other venv is active (or deactivate it)

After installing:
- [ ] Check `which python` shows venv path
- [ ] Test: `ai-assistant --version`
- [ ] Configuration created in `~/.config/ai-assistant/`
- [ ] Storage created in `~/.local/share/ai-assistant/`

---

## 🔄 Reinstallation

Safe to reinstall anytime:

```bash
# Method 1: Clean reinstall
cd ai-assistant
./uninstall.sh  # Choose what to keep
./install.sh

# Method 2: Update/repair
cd ai-assistant
source venv/bin/activate
pip install -e . --force-reinstall

# Method 3: Fresh start
cd ..
rm -rf ai-assistant
git clone https://github.com/YOUR_USERNAME/ai-assistant.git
cd ai-assistant
./install.sh
```

---

## 📊 What Takes Up Space

| Component | Size | Removable |
|-----------|------|-----------|
| Source code | ~50 MB | After uninstall |
| Virtual environment | ~500 MB | Yes (uninstall.sh) |
| Ollama models | ~5-10 GB | Optional |
| User data | ~10-100 MB | Optional |
| Configuration | <1 MB | Optional |

---

## 🆘 Emergency Cleanup

If something goes wrong and you need to remove everything:

```bash
# Nuclear option - removes EVERYTHING
cd ai-assistant
./uninstall.sh  # Say 'y' to all prompts

# Then remove source
cd ..
rm -rf ai-assistant/

# Remove Ollama (if installed)
# Linux:
sudo rm -rf /usr/local/bin/ollama
sudo rm -rf ~/.ollama

# That's it - completely clean!
```

---

## 💡 Best Practices

1. **Always use virtual environments** - Never install AI Assistant system-wide
2. **Keep configuration separate** - Don't commit API keys to git
3. **Back up important data** - Export conversations before uninstalling
4. **One project at a time** - Deactivate other venvs before switching
5. **Use the uninstaller** - Don't manually delete files unless necessary

---

## ✨ Summary

**Installing AI Assistant is SAFE because:**
- ✅ Isolated virtual environment
- ✅ No system-wide changes
- ✅ No sudo/root required
- ✅ Doesn't affect other projects
- ✅ Easy to remove completely
- ✅ No permanent PATH changes
- ✅ All data stored in user directories

**You can safely install even if:**
- Other Python projects are running
- Other virtual environments exist
- You have system packages installed
- Other AI tools are installed

**The installer will NOT:**
- Break your system Python
- Interfere with other projects
- Require administrator access
- Make irreversible changes
- Delete your data without asking

---

**Questions or concerns? Check the troubleshooting section or run `./uninstall.sh` anytime!**
