# Code Agent Tools

Comprehensive toolkit for the Enhanced Code Agent providing file operations, code search, analysis, git integration, language support, and formatting capabilities.

## Modules

### file_ops.py
**FileOperations** - File system operations with safety features

- Read/write files with caching
- Search and replace editing
- Automatic backups
- Path security validation
- File metadata retrieval

### code_search.py
**CodeSearch** - Code search and navigation utilities

- Pattern-based search (text and regex)
- Find definitions and references
- Search by type (class, function, etc)
- File structure extraction
- Symbol resolution

### code_analysis.py
**CodeAnalysis** - Code analysis and syntax validation

- Syntax checking (Python AST-based)
- Dependency analysis
- Import detection
- Language detection
- Import suggestions

### git_tools.py
**GitTools** - Git version control integration

- Status checking
- Diff viewing
- Commit operations
- Log retrieval
- Blame functionality

### language_support.py
**LanguageSupport** - Project intelligence and language detection

- Project type detection
- Test framework detection
- Project statistics
- Configuration file discovery
- Language-specific information

### formatters.py
**CodeFormatters** - Multi-language code formatting

- Auto-format with black (Python)
- Auto-format with prettier (JS/TS)
- Auto-format with gofmt (Go)
- Auto-format with rustfmt (Rust)
- Formatter availability checking

## Usage

```python
from src.agents.tools import (
    FileOperations,
    CodeSearch,
    CodeAnalysis,
    GitTools,
    LanguageSupport,
    CodeFormatters,
)
from pathlib import Path

workspace = Path.cwd()

# File operations
file_ops = FileOperations(workspace)
content = await file_ops.read_file("script.py")

# Code search
code_search = CodeSearch(workspace)
results = await code_search.search_code("def main")

# Analysis
analyzer = CodeAnalysis(workspace)
syntax = await analyzer.check_syntax("script.py")

# Git
git = GitTools(workspace)
status = await git.git_status()

# Language support
lang = LanguageSupport(workspace)
project = await lang.analyze_project()

# Formatting
formatter = CodeFormatters(workspace)
await formatter.format_code("script.py")
```

## Features

### Safety
- Path validation to prevent directory traversal
- Automatic file backups before modification
- Syntax validation before writing
- Git integration for change tracking

### Performance
- File content caching
- Efficient pattern matching
- Async/await for all I/O
- Result caching where appropriate

### Extensibility
- Easy to add new language support
- Pluggable formatter system
- Customizable search patterns
- Framework detection extensible

## Testing

See `examples/test_code_agent.py` for comprehensive test suite covering all tools.

## Documentation

See `CODE_AGENT_GUIDE.md` for complete API reference and usage examples.
