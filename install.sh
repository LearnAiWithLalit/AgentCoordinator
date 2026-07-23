#!/bin/bash
# AI Assistant Installer
# Supports: Linux, macOS, Windows (Git Bash)

# Don't exit on error initially
set +e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

echo -e "${CYAN}"
echo "╔══════════════════════════════════════╗"
echo "║   🤖 AI Assistant Installer         ║"
echo "║   Multi-Provider AI Coding Tool     ║"
echo "╚══════════════════════════════════════╝"
echo -e "${NC}"

# Detect OS
OS="$(uname -s)"
case "${OS}" in
    Linux*)     MACHINE=Linux;;
    Darwin*)    MACHINE=Mac;;
    CYGWIN*)    MACHINE=Windows;;
    MINGW*)     MACHINE=Windows;;
    *)          MACHINE="UNKNOWN:${OS}"
esac

echo -e "${BLUE}Detected OS: ${MACHINE}${NC}\n"

# Check Python version
echo -e "${YELLOW}Checking Python version...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 is not installed. Please install Python 3.10+ first.${NC}"
    exit 1
fi

python_version=$(python3 --version 2>&1 | awk '{print $2}')
required_version="3.10"

# Version comparison
if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo -e "${RED}❌ Python 3.10+ required. Current: $python_version${NC}"
    echo -e "${YELLOW}Please upgrade Python: https://www.python.org/downloads/${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Python $python_version${NC}"

# Check if already in virtual environment
if [[ "$VIRTUAL_ENV" != "" ]]; then
    echo -e "${YELLOW}⚠️  Already in a virtual environment: $VIRTUAL_ENV${NC}"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Create virtual environment
echo ""
echo -e "${YELLOW}Creating virtual environment...${NC}"
if [ -d "venv" ]; then
    echo -e "${YELLOW}⚠️  Virtual environment already exists${NC}"
    read -p "Remove and recreate? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${YELLOW}Removing old virtual environment...${NC}"
        rm -rf venv
        echo -e "${YELLOW}Creating new virtual environment...${NC}"
        python3 -m venv venv
        if [ $? -eq 0 ]; then
            echo -e "${GREEN}✓ Virtual environment created${NC}"
        else
            echo -e "${RED}❌ Failed to create virtual environment${NC}"
            exit 1
        fi
    else
        echo -e "${BLUE}ℹ Using existing virtual environment${NC}"
    fi
else
    python3 -m venv venv
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Virtual environment created${NC}"
    else
        echo -e "${RED}❌ Failed to create virtual environment${NC}"
        exit 1
    fi
fi

# Activate virtual environment
echo ""
echo -e "${YELLOW}Activating virtual environment...${NC}"
if [ "$MACHINE" = "Windows" ]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi
echo -e "${GREEN}✓ Virtual environment activated${NC}"

# Upgrade pip
echo ""
echo -e "${YELLOW}Upgrading pip...${NC}"
pip install --upgrade pip setuptools wheel --quiet
echo -e "${GREEN}✓ pip upgraded${NC}"

# Install dependencies
echo ""
echo -e "${YELLOW}Installing dependencies...${NC}"
echo -e "${BLUE}This may take a few minutes...${NC}"
pip install -r requirements.txt --quiet
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Dependencies installed${NC}"
else
    echo -e "${RED}❌ Failed to install dependencies${NC}"
    exit 1
fi

# Install package in editable mode
echo ""
echo -e "${YELLOW}Installing ai-assistant package...${NC}"
pip install -e . --quiet
echo -e "${GREEN}✓ Package installed${NC}"

# Optional: Install Playwright for browser automation
echo ""
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Optional Components${NC}"
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

echo ""
read -p "Install Playwright for browser automation? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}Installing Playwright...${NC}"
    pip install playwright --quiet
    playwright install chromium
    echo -e "${GREEN}✓ Playwright installed${NC}"
else
    echo -e "${YELLOW}⊘ Skipping Playwright${NC}"
fi

# Optional: Install Ollama
echo ""
echo -e "${YELLOW}Ollama Setup (Free Local AI Models)${NC}"
echo "Ollama provides free local AI models with no API costs."
echo ""
read -p "Install/Setup Ollama? (y/n) " -n 1 -r
echo

if [[ $REPLY =~ ^[Yy]$ ]]; then
    # Check if Ollama is already installed
    if command -v ollama &> /dev/null; then
        echo -e "${GREEN}✓ Ollama already installed${NC}"
        ollama_version=$(ollama --version 2>&1 || echo "unknown")
        echo -e "${BLUE}Version: $ollama_version${NC}"
    else
        echo -e "${YELLOW}Installing Ollama...${NC}"
        if [ "$MACHINE" = "Linux" ]; then
            curl -fsSL https://ollama.ai/install.sh | sh
        elif [ "$MACHINE" = "Mac" ]; then
            echo -e "${YELLOW}Please install Ollama manually from https://ollama.ai/download${NC}"
            echo -e "${BLUE}Or use: brew install ollama${NC}"
        elif [ "$MACHINE" = "Windows" ]; then
            echo -e "${YELLOW}Please install Ollama manually from https://ollama.ai/download${NC}"
        fi
    fi

    # Pull recommended model
    if command -v ollama &> /dev/null; then
        echo ""
        echo -e "${YELLOW}Downloading recommended model (hermes-3-llama-3.1-8b)...${NC}"
        echo -e "${BLUE}This may take several minutes...${NC}"
        read -p "Continue? (y/n) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            ollama pull hermes-3-llama-3.1-8b
            echo -e "${GREEN}✓ Model downloaded${NC}"
        fi
    fi
else
    echo -e "${YELLOW}⊘ Skipping Ollama${NC}"
fi

# Create config directory
echo ""
echo -e "${YELLOW}Setting up configuration...${NC}"
mkdir -p ~/.config/ai-assistant
mkdir -p ~/.local/share/ai-assistant/{conversations,memory,backups}

# Create basic config if it doesn't exist
if [ ! -f ~/.config/ai-assistant/config.yaml ]; then
    cat > ~/.config/ai-assistant/config.yaml << 'EOF'
version: "1.0"

providers:
  ollama:
    enabled: true
    endpoint: http://localhost:11434
    default_model: hermes-3-llama-3.1-8b

  anthropic:
    enabled: false  # Enable after adding API key

  openai:
    enabled: false  # Enable after adding API key

routing:
  mode: auto
  fallback_chain:
    - ollama
    - anthropic
    - openai

cost:
  daily_limit: 10.0
  warning_threshold: 8.0
EOF
    echo -e "${GREEN}✓ Configuration file created${NC}"
else
    echo -e "${BLUE}ℹ Configuration file already exists${NC}"
fi

# Run setup wizard
echo ""
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Setup Wizard${NC}"
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
read -p "Run interactive setup wizard? (y/n) " -n 1 -r
echo

if [[ $REPLY =~ ^[Yy]$ ]]; then
    python -m src.cli.setup
else
    echo -e "${YELLOW}⊘ Skipping setup wizard${NC}"
    echo -e "${BLUE}You can run it later with: ai-assistant setup${NC}"
fi

# Installation complete
echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}🎉 Installation Complete!${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "${CYAN}Quick Start:${NC}"
echo ""
if [ "$MACHINE" = "Windows" ]; then
    echo -e "${YELLOW}  source venv/Scripts/activate${NC}"
else
    echo -e "${YELLOW}  source venv/bin/activate${NC}"
fi
echo -e "${YELLOW}  ai-assistant start${NC}"
echo ""
echo -e "${CYAN}Or try:${NC}"
echo -e "${YELLOW}  ai-assistant chat \"Write hello world in Python\"${NC}"
echo -e "${YELLOW}  ai-assistant models list${NC}"
echo -e "${YELLOW}  ai-assistant --help${NC}"
echo ""
echo -e "${CYAN}Documentation:${NC}"
echo -e "${BLUE}  • Quick Start: QUICKSTART.md${NC}"
echo -e "${BLUE}  • User Guide: docs/USER_GUIDE.md${NC}"
echo -e "${BLUE}  • Configuration: docs/CONFIGURATION.md${NC}"
echo -e "${BLUE}  • Tutorials: docs/tutorials/${NC}"
echo ""
echo -e "${CYAN}Need API keys?${NC}"
echo -e "${BLUE}  • OpenRouter (40+ models): https://openrouter.ai${NC}"
echo -e "${BLUE}  • Anthropic Claude: https://console.anthropic.com${NC}"
echo -e "${BLUE}  • OpenAI: https://platform.openai.com${NC}"
echo ""
echo -e "${BLUE}📄 For detailed next steps, see: INSTALL_SUCCESS.md${NC}"
echo ""
echo -e "${GREEN}Happy coding! 🚀${NC}"
echo ""
