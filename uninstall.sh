#!/bin/bash
# AI Assistant Uninstaller
# Safely removes AI Assistant and its components

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

echo -e "${RED}"
echo "╔══════════════════════════════════════╗"
echo "║   🗑️  AI Assistant Uninstaller      ║"
echo "╚══════════════════════════════════════╝"
echo -e "${NC}"

# Check if we're in the right directory
if [ ! -f "install.sh" ] || [ ! -d "src" ]; then
    echo -e "${RED}❌ Error: Not in ai-assistant directory${NC}"
    echo -e "${YELLOW}Please run this from the ai-assistant root directory${NC}"
    exit 1
fi

echo -e "${YELLOW}This will remove:${NC}"
echo -e "  • Virtual environment (venv/)"
echo -e "  • Python package installation"
echo -e "  • Build artifacts (__pycache__, *.pyc, .egg-info)"
echo ""
echo -e "${BLUE}This will NOT remove:${NC}"
echo -e "  • Source code (src/)"
echo -e "  • Configuration (~/.config/ai-assistant/)"
echo -e "  • User data (~/.local/share/ai-assistant/)"
echo -e "  • Ollama models"
echo ""

read -p "Continue with uninstall? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${BLUE}Uninstall cancelled.${NC}"
    exit 0
fi

echo ""
echo -e "${YELLOW}Starting uninstall...${NC}"

# Step 1: Deactivate virtual environment if active
if [[ "$VIRTUAL_ENV" != "" ]]; then
    echo -e "${YELLOW}Deactivating virtual environment...${NC}"
    deactivate 2>/dev/null || true
    echo -e "${GREEN}✓ Virtual environment deactivated${NC}"
fi

# Step 2: Remove virtual environment
if [ -d "venv" ]; then
    echo -e "${YELLOW}Removing virtual environment...${NC}"
    rm -rf venv
    echo -e "${GREEN}✓ Virtual environment removed${NC}"
else
    echo -e "${BLUE}ℹ No virtual environment found${NC}"
fi

# Step 3: Remove Python package installation
echo -e "${YELLOW}Uninstalling Python package...${NC}"
if [ -d "*.egg-info" ] || [ -f "setup.py" ]; then
    # Try to uninstall if pip is available
    if command -v pip3 &> /dev/null; then
        pip3 uninstall -y ai-assistant 2>/dev/null || true
    fi
    echo -e "${GREEN}✓ Package uninstalled${NC}"
fi

# Step 4: Clean build artifacts
echo -e "${YELLOW}Cleaning build artifacts...${NC}"
rm -rf build/ dist/ *.egg-info
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -type f -name "*.pyc" -delete 2>/dev/null || true
find . -type f -name "*.pyo" -delete 2>/dev/null || true
find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
echo -e "${GREEN}✓ Build artifacts cleaned${NC}"

# Step 5: Remove test artifacts
echo -e "${YELLOW}Cleaning test artifacts...${NC}"
rm -rf .coverage htmlcov/ .pytest_cache/ 2>/dev/null || true
echo -e "${GREEN}✓ Test artifacts cleaned${NC}"

# Step 6: Remove storage directory (optional)
echo ""
echo -e "${CYAN}Optional: Remove local storage?${NC}"
echo -e "${YELLOW}This includes:${NC}"
echo -e "  • Conversation history"
echo -e "  • Memory database"
echo -e "  • Usage statistics"
echo -e "  • Backups"
echo ""
read -p "Remove storage directory? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    if [ -d "$HOME/.local/share/ai-assistant" ]; then
        echo -e "${YELLOW}Removing storage directory...${NC}"
        rm -rf "$HOME/.local/share/ai-assistant"
        echo -e "${GREEN}✓ Storage removed${NC}"
    else
        echo -e "${BLUE}ℹ No storage directory found${NC}"
    fi
else
    echo -e "${BLUE}ℹ Keeping storage directory${NC}"
fi

# Step 7: Remove configuration (optional)
echo ""
echo -e "${CYAN}Optional: Remove configuration?${NC}"
echo -e "${YELLOW}This includes:${NC}"
echo -e "  • API keys"
echo -e "  • Provider settings"
echo -e "  • Preferences"
echo ""
read -p "Remove configuration? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    if [ -d "$HOME/.config/ai-assistant" ]; then
        echo -e "${YELLOW}Removing configuration...${NC}"
        rm -rf "$HOME/.config/ai-assistant"
        echo -e "${GREEN}✓ Configuration removed${NC}"
    else
        echo -e "${BLUE}ℹ No configuration directory found${NC}"
    fi
else
    echo -e "${BLUE}ℹ Keeping configuration${NC}"
fi

# Step 8: Remove Ollama models (optional)
if command -v ollama &> /dev/null; then
    echo ""
    echo -e "${CYAN}Optional: Remove Ollama models?${NC}"
    echo -e "${YELLOW}This will remove downloaded AI models (can be large)${NC}"
    echo ""
    read -p "Remove Ollama models? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${YELLOW}Removing Ollama models...${NC}"
        ollama rm hermes-3-llama-3.1-8b 2>/dev/null || true
        echo -e "${GREEN}✓ Ollama models removed${NC}"
    else
        echo -e "${BLUE}ℹ Keeping Ollama models${NC}"
    fi
fi

# Step 9: Summary
echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✓ Uninstall Complete${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "${CYAN}What was removed:${NC}"
echo -e "  ✓ Virtual environment"
echo -e "  ✓ Python package installation"
echo -e "  ✓ Build and test artifacts"
echo ""
echo -e "${CYAN}What remains:${NC}"
echo -e "  • Source code (can be deleted manually)"
if [ -d "$HOME/.config/ai-assistant" ]; then
    echo -e "  • Configuration (~/.config/ai-assistant/)"
fi
if [ -d "$HOME/.local/share/ai-assistant" ]; then
    echo -e "  • User data (~/.local/share/ai-assistant/)"
fi
echo ""
echo -e "${YELLOW}To reinstall:${NC}"
echo -e "  ./install.sh"
echo ""
echo -e "${YELLOW}To completely remove source code:${NC}"
echo -e "  cd .."
echo -e "  rm -rf ai-assistant/"
echo ""
