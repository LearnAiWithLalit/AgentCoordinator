# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned
- Web UI for monitoring and configuration
- VS Code extension integration
- Google Gemini provider support
- Plugin system for third-party extensions
- Cloud sync (optional, encrypted)

## [1.0.0] - 2026-07-23

### Added
- **Multi-Provider Support**: Ollama, Anthropic Claude, and OpenAI GPT
- **Provider Abstraction Layer**: Unified interface for all providers
- **Automatic Failover System**: Circuit breaker pattern with intelligent routing
- **Three Operating Modes**: Auto, Local-Only, and Cloud-Only
- **Specialized Agents**:
  - Code Agent: File operations, code search, git integration
  - Chat Agent (Hermes): Multiple conversation modes
  - Browser Agent: Playwright automation, testing workflows
  - Memory Agent: ChromaDB-based long-term memory and RAG
- **Token Tracking and Cost Management**:
  - Real-time cost tracking
  - Daily and monthly budgets
  - Per-provider breakdown
  - Cost alerts and warnings
- **Local-First Data Persistence**:
  - SQLite for structured data
  - ChromaDB for vector storage
  - JSON export for portability
- **Configuration System**:
  - YAML-based configuration
  - 4-tier precedence (env, user, project, default)
  - Environment variable support
- **Advanced Failover Features**:
  - Circuit breaker with automatic recovery
  - Health monitoring and provider status tracking
  - Exponential backoff retry logic
  - Quota management
  - Analytics and performance tracking
- **Storage Features**:
  - Conversation persistence
  - Session management
  - Agent state tracking
  - File tracking system
  - Import/export functionality
  - Automatic cleanup
- **Comprehensive Documentation**:
  - Installation guide
  - User guide
  - Developer guide
  - API reference
  - Configuration reference
  - Architecture documentation
  - Troubleshooting guide
  - FAQ

### Changed
- N/A (initial release)

### Deprecated
- N/A (initial release)

### Removed
- N/A (initial release)

### Fixed
- N/A (initial release)

### Security
- API keys stored securely via environment variables
- Configuration files with restricted permissions
- No API keys logged or displayed in UI

## Release Notes

### Version 1.0.0 - Initial Release

This is the first stable release of AI Assistant, a multi-provider AI coding assistant with local-first design and intelligent failover capabilities.

**Highlights**:
- 🔄 Seamless switching between Ollama, Anthropic, and OpenAI
- 🤖 Four specialized agents for different workflows
- 💰 Built-in cost tracking and budget management
- 🛡️ Automatic failover with circuit breaker pattern
- 🔒 Local-first data storage with SQLite + ChromaDB
- ⚡ Streaming responses from all providers

**Provider Support**:
- Ollama (local models): codellama, llama3.1, mistral, deepseek-coder
- Anthropic: claude-opus-4, claude-3-5-sonnet, claude-3-5-haiku
- OpenAI: gpt-4o, gpt-4o-mini, gpt-4-turbo, gpt-3.5-turbo

**Breaking Changes**: None (initial release)

**Migration Guide**: N/A (initial release)

**Known Issues**:
- CLI interface is still under development (Task #10)
- Test suite incomplete (Task #13)
- Web UI not yet implemented (planned for v1.1)

**Upgrade Instructions**: N/A (initial release)

---

## Version History

| Version | Release Date | Highlights |
|---------|--------------|------------|
| 1.0.0 | 2026-07-23 | Initial release with multi-provider support |

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for information on how to contribute to this project.

## Links

- [GitHub Repository](https://github.com/...)
- [Documentation](docs/)
- [Issue Tracker](https://github.com/.../issues)
- [Release Notes](https://github.com/.../releases)
