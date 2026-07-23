# Video Tutorial Script

5-10 minute installation and first-use walkthrough for YouTube/social media.

## Video Structure

**Total Duration:** 8-10 minutes  
**Target Audience:** Developers new to AI coding assistants  
**Format:** Screen recording with voiceover

---

## Scene 1: Introduction (0:00 - 0:45)

**Visual:** Title card with logo

**Script:**
> "Hey developers! Today I'll show you how to install and use AI Assistant - a powerful, local-first AI coding tool with multi-provider support.
>
> Whether you want to use free local models, cloud providers like Claude and GPT, or both - AI Assistant handles it all with automatic failover and cost optimization.
>
> Let's get started!"

**On Screen:**
- Project logo
- Key features bullets
- GitHub repo link

---

## Scene 2: Prerequisites Check (0:45 - 1:15)

**Visual:** Terminal window

**Script:**
> "First, let's check if you have Python 3.10 or higher installed."

**Commands:**
```bash
python3 --version
# Shows: Python 3.11.5
```

**Script:**
> "Great! If you don't have Python 3.10+, pause here and install it from python.org."

**On Screen:**
- Highlight Python version
- Link to Python downloads

---

## Scene 3: Installation (1:15 - 3:00)

**Visual:** Terminal with clone and install

**Script:**
> "Installation is super simple. Just clone the repo and run the install script."

**Commands:**
```bash
git clone https://github.com/YOUR_USERNAME/ai-assistant.git
cd ai-assistant
./install.sh
```

**Script (during install):**
> "The installer automatically:
> - Creates a virtual environment
> - Installs all dependencies
> - Optionally installs Playwright for browser automation
> - And can even set up Ollama for free local models"

**Visual:** Show installer progress
- ✓ Python check
- ✓ Virtual environment
- ✓ Dependencies
- Installation options prompts

**Script:**
> "I'll say yes to Ollama so we can use free local models.
> This downloads a small AI model that runs entirely on your computer - no API costs!"

**Commands:**
```bash
# Installer prompts:
# "Install Ollama? (y/n)" → y
# "Download recommended model? (y/n)" → y
```

---

## Scene 4: Setup Wizard (3:00 - 4:30)

**Visual:** Setup wizard interface

**Script:**
> "After installation, the setup wizard guides you through configuration."

**Visual:** Show wizard screens

**Script:**
> "Step 1: Provider Selection
> I'll enable Ollama for free local models. You can also add API keys for Claude or GPT if you have them."

**Visual:** Provider selection screen

**Script:**
> "Step 2: Operating Mode
> I'll choose 'auto' mode - this tries free local models first and falls back to cloud only if needed. Perfect for saving costs!"

**Visual:** Mode selection table

**Script:**
> "Step 3: Budget Limits
> You can set daily spending limits to control API costs. I'll set $10 per day."

**Visual:** Budget configuration

**Script:**
> "And that's it! Setup complete in under a minute."

---

## Scene 5: First Interactive Session (4:30 - 6:30)

**Visual:** Launch assistant

**Script:**
> "Now let's start our first session!"

**Commands:**
```bash
source venv/bin/activate
ai-assistant start
```

**Visual:** AI Assistant welcome screen with ASCII art

**Script:**
> "Beautiful! Now let's ask it to write some code."

**Interaction 1: Simple Code**
```
You: Write a Python function to fetch JSON from an API with error handling

AI: [Shows generated code with try-except, requests, JSON parsing]

You: Add retry logic with exponential backoff

AI: [Updates code with retry decorator]
```

**Script:**
> "Notice it's using the local Ollama model - completely free! And the responses are fast."

**Interaction 2: Check Cost**
```
You: /cost

AI: Session: $0.00 | Today: $0.00 | Provider: ollama (local)
```

**Script:**
> "Zero cost because we're using local models!"

**Interaction 3: List Models**
```
You: /models list

AI: [Shows available models from all providers]
```

**Script:**
> "We can switch models anytime. Let's try a cloud model for comparison."

**Interaction 4: Switch Model**
```
You: /model anthropic/claude-3.5-sonnet

AI: Switched to: anthropic/claude-3.5-sonnet

You: Explain the code you just wrote

AI: [Detailed explanation]

You: /cost

AI: Session: $0.003 | Today: $0.003
```

**Script:**
> "Cloud models cost a bit but give more detailed responses. The choice is yours!"

---

## Scene 6: Agent Demo (6:30 - 7:30)

**Visual:** Switch between agents

**Script:**
> "AI Assistant has specialized agents for different tasks."

**Demo 1: Code Agent**
```
You: /code

AI: Code agent activated

You: Review this function for bugs
[paste code]

AI: [Provides detailed code review with suggestions]
```

**Demo 2: Chat Modes**
```
You: /chat

AI: Chat agent activated

You: mode teacher

AI: Teacher mode - I'll provide detailed educational explanations

You: Explain asyncio

AI: [Detailed educational explanation with examples]
```

**Demo 3: Browser Agent**
```
You: /browse

AI: Browser agent activated (requires Playwright)

You: Take a screenshot of example.com

AI: [Opens browser, captures screenshot, shows it]
```

---

## Scene 7: One-Shot Commands (7:30 - 8:15)

**Visual:** Terminal with one-shot commands

**Script:**
> "You don't always need an interactive session. Use one-shot commands for quick tasks."

**Commands:**
```bash
# Quick question
ai-assistant chat "What's the difference between list and tuple?"

# Generate code
ai-assistant code "Create a FastAPI hello world"

# Check status
ai-assistant status

# View models
ai-assistant models list

# Check spending
ai-assistant cost --today
```

**Script:**
> "Perfect for integrating into scripts or just quick questions."

---

## Scene 8: Cost Optimization Tips (8:15 - 9:00)

**Visual:** Cost dashboard

**Script:**
> "Here are some tips to save money:
>
> 1. Use 'auto' mode - tries free local models first
> 2. Set daily budgets to avoid surprises
> 3. Use cheaper models for simple tasks
> 4. Check the /optimize command for suggestions"

**Commands:**
```
You: /optimize

AI: Cost optimization suggestions:
    • 70% of your requests could use local models
    • Switch to gpt-4o-mini for simple tasks (75% cheaper)
    • Potential savings: $12.50/month
```

---

## Scene 9: Wrap Up (9:00 - 9:45)

**Visual:** Split screen showing docs

**Script:**
> "That's AI Assistant! Let's recap:
>
> ✓ Easy installation with automated script
> ✓ Free local models with Ollama
> ✓ Optional cloud providers for best quality
> ✓ Automatic failover and cost optimization
> ✓ Specialized agents for different workflows
>
> Check out the documentation for advanced features:
> - Memory agent for long-term knowledge
> - Custom model configurations
> - Browser automation
> - And much more!"

**On Screen:**
- GitHub repo link
- Documentation links
- Discord/community links

**Script:**
> "Links are in the description. Star the repo if you found this helpful, and let me know in the comments what you build with it!
>
> Happy coding!"

---

## Video Description Template

```
🤖 AI Assistant - Multi-Provider AI Coding Tool

Install and start using AI Assistant in under 10 minutes! This video shows you how to:
✓ Install with automated script
✓ Set up free local models (Ollama)
✓ Configure cloud providers (optional)
✓ Use specialized agents
✓ Optimize costs

📚 Resources:
• GitHub: https://github.com/YOUR_USERNAME/ai-assistant
• Documentation: https://github.com/YOUR_USERNAME/ai-assistant/tree/main/docs
• Quick Start: https://github.com/YOUR_USERNAME/ai-assistant/blob/main/QUICKSTART.md

⏱️ Timestamps:
0:00 Introduction
0:45 Prerequisites
1:15 Installation
3:00 Setup Wizard
4:30 First Session
6:30 Agent Demo
7:30 One-Shot Commands
8:15 Cost Optimization
9:00 Wrap Up

🔑 Features:
• Multi-provider support (Ollama, Claude, GPT, OpenRouter)
• Intelligent failover
• Cost tracking & optimization
• Specialized agents (Code, Chat, Browser, Memory)
• Local-first privacy
• Streaming responses

💰 Pricing:
• Local models (Ollama): FREE
• Cloud models: Pay-as-you-go with budget controls
• OpenRouter: Access 40+ models with one API key

🛠️ Requirements:
• Python 3.10+
• Linux, macOS, or Windows
• 4GB RAM (8GB+ recommended for local models)

📖 Chapters:
Installation: 1:15
Setup: 3:00
Usage: 4:30
Advanced: 6:30

#AI #Coding #Python #Developer #Tools #OpenSource #Claude #GPT #Ollama

---

Support the project:
⭐ Star on GitHub
🐛 Report bugs
💡 Suggest features
🤝 Contribute code

Built with ❤️ for developers who want control over their AI tools.
```

---

## B-Roll Footage Ideas

1. **Code being written in real-time** - Show agent generating code
2. **Cost dashboard animations** - Savings visualization
3. **Multiple terminals** - Different agents running simultaneously
4. **Browser automation** - Visual web testing
5. **Model switching** - Seamless provider transitions

---

## Thumbnail Ideas

**Option 1: "Before/After"**
- Left: Developer struggling with code
- Right: AI Assistant helping smoothly
- Text: "10x YOUR CODING"

**Option 2: "Cost Savings"**
- Large "$0" with "FREE LOCAL MODELS"
- AI Assistant logo
- "Multi-Provider AI Coding"

**Option 3: "Feature Grid"**
- 4 quadrants showing: Code, Chat, Browser, Memory agents
- Center: AI Assistant logo
- Text: "4 AGENTS, 1 TOOL"

---

## Social Media Clips (30-60 seconds)

### Clip 1: "Installation in 30 seconds"
```
Quick cut showing:
./install.sh → Setup wizard → First response
Text overlay: "From install to coding in 30 seconds"
```

### Clip 2: "Free vs Paid Models"
```
Split screen comparison:
Left: Ollama (free, fast, good)
Right: Claude (paid, best quality)
Text: "You choose!"
```

### Clip 3: "Cost Optimization"
```
Show /cost command revealing $0.00
Text overlay: "FREE local models"
"Or use cloud with automatic cost optimization"
```

---

## Follow-Up Video Ideas

1. **Advanced Features Deep Dive** (15 min)
   - Memory agent with RAG
   - Custom model configs
   - Integration with VS Code

2. **Cost Optimization Masterclass** (8 min)
   - Detailed provider comparison
   - Budget strategies
   - Real usage examples

3. **Build a Project With AI Assistant** (20 min)
   - Full app development
   - Using all agents
   - Git workflow integration

4. **Browser Agent Tutorial** (10 min)
   - Web scraping
   - Testing automation
   - Form filling

---

## Recording Checklist

- [ ] Clean terminal setup (zsh with good theme)
- [ ] High resolution (1920x1080 minimum)
- [ ] Clear audio (test microphone)
- [ ] Prepare code examples in advance
- [ ] Test all commands before recording
- [ ] Have API keys ready (for cloud demo)
- [ ] Prepare fallback if live demo fails
- [ ] Background music (soft, non-distracting)
- [ ] Chapters/timestamps in description
- [ ] Pin comment with common issues/solutions
- [ ] Prepare thumbnail options (A/B test)

---

## Engagement Hooks

**Opening Hook:**
"Stop paying $20/month for AI coding tools. I'll show you a FREE alternative that's even better."

**Mid-roll Hook:**
"Wait until you see the cost optimization - this will save you hundreds per month."

**Closing Hook:**
"I've saved $500 in API costs using this. Link in description - try it yourself!"

---

## Community Building

**Call to Action:**
- Star the repo
- Join Discord
- Share your projects
- Contribute features
- Report bugs

**Pin Comment:**
"🎯 Quick Links:
📦 Install: [link]
📚 Docs: [link]  
💬 Discord: [link]
🐛 Issues: [link]

Drop a comment if you have questions!"
