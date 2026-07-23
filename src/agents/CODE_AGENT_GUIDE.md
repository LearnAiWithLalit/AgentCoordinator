# Enhanced Code Agent - Complete Guide

The Enhanced Code Agent is a comprehensive, production-ready coding assistant with aider-like capabilities. It provides advanced file operations, code analysis, git integration, and intelligent project understanding.

## Table of Contents

1. [Overview](#overview)
2. [Core Features](#core-features)
3. [Tool Categories](#tool-categories)
4. [Usage Examples](#usage-examples)
5. [Safety Features](#safety-features)
6. [Language Support](#language-support)
7. [Best Practices](#best-practices)
8. [API Reference](#api-reference)

---

## Overview

The Enhanced Code Agent (`EnhancedCodeAgent`) is built on top of the base agent framework and extends it with six major tool categories:

- **File Operations**: Read, write, edit, create, delete files
- **Code Search**: Find definitions, references, patterns
- **Code Analysis**: Syntax validation, dependency detection
- **Git Integration**: Status, diff, commit, log, blame
- **Language Support**: Project intelligence, framework detection
- **Code Formatting**: Auto-format with language-specific tools

### Architecture

```
EnhancedCodeAgent
├── FileOperations
│   ├── File caching
│   ├── Automatic backups
│   └── Path security
├── CodeSearch
│   ├── Pattern matching
│   ├── AST-based search
│   └── Symbol resolution
├── CodeAnalysis
│   ├── Syntax checking
│   ├── Import analysis
│   └── Language detection
├── GitTools
│   ├── Repository operations
│   └── Change tracking
├── LanguageSupport
│   ├── Project detection
│   └── Framework intelligence
└── CodeFormatters
    └── Multi-language formatting
```

---

## Core Features

### 1. Multi-File Awareness

The agent tracks recently edited files and maintains context across operations:

```python
# Agent automatically tracks file context
agent.get_recent_files(limit=10)
# Returns list of recently modified files

# File change history
agent.file_change_history
# List of all operations performed
```

### 2. Automatic Backups

All file modifications create automatic backups:

```python
# Writes with backup by default
await agent.file_ops.write_file("important.py", content, backup=True)
# Creates: .backups/important.py.{hash}.bak
```

### 3. Syntax Validation

Code is validated before writing to prevent syntax errors:

```python
# Check syntax before writing
result = await agent.code_analysis.check_syntax("script.py", language="python")
if result['valid']:
    await agent.file_ops.write_file("script.py", content)
```

### 4. Git Integration

Seamless git workflow integration:

```python
# Check status
status = await agent.git_tools.git_status()

# Commit changes
await agent.git_tools.git_commit("Add new feature", files=["module.py"])

# View diff
diff = await agent.git_tools.git_diff("module.py")
```

### 5. Project Intelligence

Automatic project type and framework detection:

```python
# Analyze entire project
analysis = await agent.language_support.analyze_project()
# Returns: project_type, config_files, statistics

# Detect test framework
tests = await agent.language_support.detect_test_framework()
# Returns: frameworks detected (pytest, jest, etc)
```

---

## Tool Categories

### File Operations

#### `read_file(path, cache=True)`
Read file with caching support.

**Parameters:**
- `path`: File path (relative or absolute)
- `cache`: Enable content caching (default: True)

**Returns:**
```python
{
    "success": True,
    "path": "/full/path/to/file",
    "content": "file contents",
    "size": 1234,
    "lines": 45,
    "cached": False
}
```

#### `write_file(path, content, backup=True, create_dirs=True)`
Write file with automatic backup.

**Parameters:**
- `path`: File path
- `content`: Content to write
- `backup`: Create backup before writing (default: True)
- `create_dirs`: Create parent directories (default: True)

**Returns:**
```python
{
    "success": True,
    "path": "/full/path",
    "size": 1234,
    "lines": 45,
    "backup": "/path/to/backup"
}
```

#### `edit_file(path, search, replace, count=-1)`
Search and replace within file.

**Parameters:**
- `path`: File path
- `search`: Text to search for
- `replace`: Replacement text
- `count`: Max replacements (-1 for all)

**Returns:**
```python
{
    "success": True,
    "replacements": 3,
    "original_size": 1000,
    "new_size": 1050
}
```

#### `create_file(path, content="")`
Create new file (fails if exists).

#### `delete_file(path, backup=True)`
Delete file with optional backup.

#### `list_files(pattern="*", recursive=True)`
List files matching glob pattern.

**Returns:**
```python
{
    "success": True,
    "files": ["src/main.py", "src/utils.py"],
    "count": 2
}
```

#### `get_file_info(path)`
Get file metadata and statistics.

**Returns:**
```python
{
    "success": True,
    "path": "/full/path",
    "name": "main.py",
    "extension": ".py",
    "size": 1234,
    "lines": 45,
    "words": 300,
    "modified": 1689123456.0
}
```

---

### Code Search

#### `search_code(pattern, file_pattern="*", regex=False, case_sensitive=False, max_results=100)`
Search for code patterns.

**Parameters:**
- `pattern`: Search pattern (text or regex)
- `file_pattern`: File glob pattern (e.g., "*.py")
- `regex`: Use regex matching
- `case_sensitive`: Case-sensitive search
- `max_results`: Maximum results

**Example:**
```python
# Text search
results = await agent.code_search.search_code("MyClass")

# Regex search
results = await agent.code_search.search_code(
    r"def\s+\w+\(.*\):",
    regex=True
)
```

**Returns:**
```python
{
    "success": True,
    "pattern": "MyClass",
    "results": [
        {
            "file": "src/module.py",
            "line": 10,
            "content": "class MyClass:",
            "match": "MyClass"
        }
    ],
    "count": 1,
    "truncated": False
}
```

#### `find_definition(symbol, file_pattern="*.py")`
Find where a symbol is defined.

**Example:**
```python
result = await agent.code_search.find_definition("process_data")
```

#### `find_references(symbol, file_pattern="*")`
Find all references to a symbol.

**Example:**
```python
result = await agent.code_search.find_references("API_KEY")
```

#### `search_by_type(type_name, file_pattern="*.py")`
Search for specific code constructs.

**Supported types:**
- `class`: Class definitions
- `function`: Function definitions
- `async`: Async function definitions
- `method`: Method definitions
- `const`: Constant definitions
- `import`: Import statements

**Example:**
```python
# Find all classes
classes = await agent.code_search.search_by_type("class")

# Find all imports
imports = await agent.code_search.search_by_type("import")
```

#### `get_file_structure(path)`
Extract file outline/structure.

**Returns:**
```python
{
    "success": True,
    "path": "src/main.py",
    "structure": [
        {
            "type": "class",
            "name": "MyClass",
            "line": 10,
            "indent": 0
        },
        {
            "type": "function",
            "name": "my_function",
            "line": 20,
            "indent": 4
        }
    ],
    "count": 2
}
```

---

### Code Analysis

#### `check_syntax(path, language=None)`
Validate file syntax.

**Languages supported:**
- Python (uses AST)
- JavaScript/TypeScript (basic validation)

**Example:**
```python
result = await agent.code_analysis.check_syntax("script.py")
if not result['valid']:
    print(f"Syntax error: {result['message']}")
```

**Returns (valid):**
```python
{
    "success": True,
    "valid": True,
    "language": "python",
    "message": "Syntax is valid"
}
```

**Returns (invalid):**
```python
{
    "success": True,
    "valid": False,
    "language": "python",
    "error": "SyntaxError: ...",
    "line": 10,
    "offset": 5,
    "message": "invalid syntax"
}
```

#### `analyze_dependencies(path)`
Analyze file imports and dependencies.

**Example:**
```python
result = await agent.code_analysis.analyze_dependencies("main.py")
for imp in result['imports']:
    print(f"{imp['type']}: {imp['module']}")
```

**Returns:**
```python
{
    "success": True,
    "language": "python",
    "imports": [
        {
            "type": "import",
            "module": "os",
            "alias": None,
            "line": 1
        },
        {
            "type": "from_import",
            "module": "pathlib",
            "name": "Path",
            "alias": None,
            "line": 2
        }
    ],
    "count": 2
}
```

#### `suggest_imports(symbol)`
Suggest import statements for a symbol.

**Example:**
```python
suggestions = await agent.code_analysis.suggest_imports("Path")
# Returns: from pathlib import Path
```

#### `detect_language(path)`
Detect programming language from file.

**Example:**
```python
result = await agent.code_analysis.detect_language("script.js")
# Returns: {"language": "javascript"}
```

---

### Git Integration

#### `git_status()`
Get working tree status.

**Returns:**
```python
{
    "success": True,
    "files": {
        "modified": ["src/main.py"],
        "added": ["src/new.py"],
        "deleted": ["old.py"],
        "untracked": ["test.py"]
    },
    "has_changes": True
}
```

#### `git_diff(path=None, staged=False)`
Show git diff for changes.

**Parameters:**
- `path`: Specific file (None for all)
- `staged`: Show staged changes

**Example:**
```python
# All unstaged changes
diff = await agent.git_tools.git_diff()

# Specific file
diff = await agent.git_tools.git_diff("src/main.py")

# Staged changes
diff = await agent.git_tools.git_diff(staged=True)
```

#### `git_commit(message, files=None)`
Commit changes to git.

**Parameters:**
- `message`: Commit message
- `files`: Specific files to commit (None for all staged)

**Example:**
```python
# Commit specific files
result = await agent.git_tools.git_commit(
    "Add new feature",
    files=["src/feature.py", "tests/test_feature.py"]
)

# Commit all staged
result = await agent.git_tools.git_commit("Update documentation")
```

#### `git_log(n=10)`
Get recent commit history.

**Returns:**
```python
{
    "success": True,
    "commits": [
        {
            "hash": "abc123...",
            "author": "John Doe",
            "email": "john@example.com",
            "date": "2026-07-23T12:00:00",
            "message": "Initial commit"
        }
    ],
    "count": 1
}
```

#### `git_blame(path, line=None)`
Get git blame for file.

---

### Language Support

#### `analyze_project()`
Comprehensive project analysis.

**Returns:**
```python
{
    "success": True,
    "project_type": {
        "languages": ["python", "javascript"],
        "primary": "python"
    },
    "config_files": [
        "setup.py",
        "package.json",
        ".gitignore"
    ],
    "stats": {
        "total_files": 50,
        "total_lines": 5000,
        "by_language": {
            "python": {"files": 30, "lines": 3000},
            "javascript": {"files": 20, "lines": 2000}
        }
    }
}
```

#### `detect_test_framework()`
Detect testing frameworks in project.

**Returns:**
```python
{
    "success": True,
    "frameworks": [
        {"name": "pytest", "language": "python"},
        {"name": "jest", "language": "javascript"}
    ],
    "has_tests": True
}
```

#### `suggest_next_files(current_files, context)`
Suggest relevant files based on context.

**Example:**
```python
suggestions = await agent.language_support.suggest_next_files(
    current_files=["src/module.py"],
    context="working on tests"
)
# May suggest: tests/test_module.py
```

#### `get_language_info(language)`
Get information about a programming language.

**Returns:**
```python
{
    "success": True,
    "language": "python",
    "info": {
        "extensions": [".py"],
        "formatter": "black",
        "linter": "pylint",
        "test_framework": "pytest",
        "package_manager": "pip"
    }
}
```

---

### Code Formatting

#### `format_code(path, formatter=None)`
Format code file with appropriate formatter.

**Formatters supported:**
- **Python**: black
- **JavaScript/TypeScript**: prettier
- **Go**: gofmt
- **Rust**: rustfmt

**Example:**
```python
# Auto-detect formatter
result = await agent.formatters.format_code("script.py")

# Specify formatter
result = await agent.formatters.format_code("app.js", formatter="prettier")
```

**Returns:**
```python
{
    "success": True,
    "formatted": True,
    "message": "File formatted successfully"
}
```

#### `check_formatter_available(formatter)`
Check if formatter is installed.

**Example:**
```python
has_black = await agent.formatters.check_formatter_available("black")
if not has_black:
    print("Install black: pip install black")
```

---

## Usage Examples

### Example 1: Simple File Edit

```python
from src.agents import EnhancedCodeAgent
from pathlib import Path

# Initialize agent
agent = EnhancedCodeAgent(workspace_dir=Path.cwd())

# Read file
content = await agent.file_ops.read_file("main.py")

# Edit file
await agent.file_ops.edit_file(
    "main.py",
    search="old_function_name",
    replace="new_function_name"
)

# Validate syntax
syntax = await agent.code_analysis.check_syntax("main.py")
if syntax['valid']:
    print("✓ Syntax valid")

# Commit changes
await agent.git_tools.git_commit(
    "Refactor: rename function",
    files=["main.py"]
)
```

### Example 2: Multi-File Refactoring

```python
# Find all references to a symbol
refs = await agent.code_search.find_references("OLD_CONSTANT")

# Update each file
for ref in refs['references']:
    await agent.file_ops.edit_file(
        ref['file'],
        search="OLD_CONSTANT",
        replace="NEW_CONSTANT"
    )

# Verify changes
for ref in refs['references']:
    syntax = await agent.code_analysis.check_syntax(ref['file'])
    assert syntax['valid'], f"Syntax error in {ref['file']}"

# Commit all changes
files = [ref['file'] for ref in refs['references']]
await agent.git_tools.git_commit("Rename constant", files=files)
```

### Example 3: Code Analysis Pipeline

```python
# Analyze project
analysis = await agent.language_support.analyze_project()
print(f"Project type: {analysis['project_type']['primary']}")
print(f"Total lines: {analysis['stats']['total_lines']}")

# Find all classes
classes = await agent.code_search.search_by_type("class")
print(f"Found {classes['count']} classes")

# Analyze dependencies for each file
for cls in classes['items']:
    deps = await agent.code_analysis.analyze_dependencies(cls['file'])
    print(f"{cls['file']}: {deps['count']} imports")

# Check syntax for all Python files
files = await agent.file_ops.list_files("*.py")
for file in files['files']:
    syntax = await agent.code_analysis.check_syntax(file)
    if not syntax['valid']:
        print(f"✗ Syntax error in {file}")
```

### Example 4: Slash Commands

```python
# The agent supports special slash commands
context = AgentContext()

# Edit a file
response = await agent.process("/edit src/main.py", context)

# Search codebase
response = await agent.process("/search TODO", context)

# Run tests
response = await agent.process("/test", context)

# Show git diff
response = await agent.process("/diff", context)

# Commit changes
response = await agent.process("/commit 'Add feature'", context)

# Analyze project
response = await agent.process("/analyze", context)
```

---

## Safety Features

### 1. Path Security

All file paths are validated to prevent directory traversal:

```python
# Safe: stays within workspace
await agent.file_ops.read_file("../sibling/file.py")  # OK if within workspace

# Blocked: escapes workspace
await agent.file_ops.read_file("../../../../etc/passwd")  # ValueError
```

### 2. Automatic Backups

Files are backed up before modification:

```python
# Backup created automatically
await agent.file_ops.write_file("important.py", new_content)
# Creates: .backups/important.py.{hash}.bak

# Restore from backup if needed
backup_dir = agent.file_ops.backup_dir
```

### 3. Syntax Validation

Prevent writing invalid code:

```python
# Validate before writing
syntax = await agent.code_analysis.check_syntax("temp.py")
if syntax['valid']:
    await agent.file_ops.write_file("script.py", content)
else:
    print(f"Invalid syntax: {syntax['error']}")
```

### 4. Git Integration

Track all changes in version control:

```python
# Always commit logical units
status = await agent.git_tools.git_status()
if status['has_changes']:
    await agent.git_tools.git_commit("Describe changes here")
```

### 5. Confirmation for Destructive Operations

```python
# Delete with backup (default)
await agent.file_ops.delete_file("old.py", backup=True)

# Delete without backup (requires explicit flag)
await agent.file_ops.delete_file("temp.py", backup=False)
```

---

## Language Support

### Python
- **Syntax**: AST-based validation
- **Formatter**: black
- **Linter**: pylint (detection only)
- **Test Framework**: pytest detection
- **Imports**: Full import analysis

### JavaScript/TypeScript
- **Syntax**: Basic validation
- **Formatter**: prettier
- **Linter**: eslint (detection only)
- **Test Framework**: jest, mocha, vitest
- **Imports**: ES6/CommonJS detection

### Go
- **Formatter**: gofmt
- **Test Framework**: go test
- **Package Manager**: go mod

### Rust
- **Formatter**: rustfmt
- **Linter**: clippy (detection only)
- **Test Framework**: cargo test
- **Package Manager**: cargo

### Others
- Basic file operations supported for all languages
- Syntax checking requires language-specific implementation

---

## Best Practices

### 1. Always Validate Syntax

```python
# Check syntax before writing
syntax = await agent.code_analysis.check_syntax(path)
if syntax['valid']:
    await agent.file_ops.write_file(path, content)
```

### 2. Use Git for All Changes

```python
# Work in logical units
await agent.file_ops.write_file("feature.py", content)
await agent.file_ops.write_file("test_feature.py", test_content)
await agent.git_tools.git_commit("Add feature with tests")
```

### 3. Enable Caching for Repeated Reads

```python
# Cache enabled by default
content1 = await agent.file_ops.read_file("config.py", cache=True)
content2 = await agent.file_ops.read_file("config.py", cache=True)  # From cache
```

### 4. Format After Editing

```python
# Edit then format
await agent.file_ops.edit_file("module.py", old, new)
await agent.formatters.format_code("module.py")
```

### 5. Track Context

```python
# Agent tracks recent files automatically
recent = agent.get_recent_files()
print(f"Recently modified: {recent}")

# Check change history
for change in agent.file_change_history[-5:]:
    print(f"{change['operation']}: {change['file']}")
```

### 6. Clear Caches Periodically

```python
# After major changes
agent.clear_caches()
```

---

## API Reference

### EnhancedCodeAgent

**Constructor:**
```python
EnhancedCodeAgent(
    provider: Optional[BaseProvider] = None,
    collaboration_manager: Optional[CollaborationManager] = None,
    workspace_dir: Optional[Path] = None
)
```

**Methods:**

- `process(message: str, context: AgentContext) -> dict[str, Any]`
  - Process user message with full LLM capabilities

- `stream_process(message: str, context: AgentContext) -> AsyncIterator[str]`
  - Stream response generation

- `can_handle(message: str, context: Optional[AgentContext]) -> bool`
  - Check if agent can handle message

- `get_recent_files(limit: int = 10) -> list[str]`
  - Get recently modified files

- `clear_caches() -> None`
  - Clear all internal caches

**Properties:**

- `file_ops: FileOperations` - File operation tools
- `code_search: CodeSearch` - Code search tools
- `code_analysis: CodeAnalysis` - Analysis tools
- `git_tools: GitTools` - Git integration
- `language_support: LanguageSupport` - Language intelligence
- `formatters: CodeFormatters` - Formatting tools
- `recent_files: list[str]` - Recently modified files
- `file_change_history: list[dict]` - Change tracking

---

## Testing

Run comprehensive tests:

```bash
cd ai-assistant
python examples/test_code_agent.py
```

Tests cover:
- File operations (create, read, write, edit, delete)
- Code search (pattern matching, definitions, references)
- Code analysis (syntax checking, dependency detection)
- Git integration (status, commit, diff, log)
- Language support (project detection, framework detection)
- Code formatting (multi-language support)
- Complete workflows (end-to-end scenarios)

---

## Troubleshooting

### Issue: Formatter not found

**Solution:** Install the required formatter:
```bash
# Python
pip install black

# JavaScript
npm install -g prettier

# Go
go install golang.org/x/tools/cmd/gofmt@latest

# Rust
rustup component add rustfmt
```

### Issue: Git operations fail

**Solution:** Ensure git is initialized:
```bash
cd /path/to/workspace
git init
git config user.name "Your Name"
git config user.email "your@email.com"
```

### Issue: Path security error

**Solution:** Ensure paths are within workspace:
```python
# Use relative paths
await agent.file_ops.read_file("src/module.py")

# Or absolute paths within workspace
await agent.file_ops.read_file(str(workspace_dir / "src/module.py"))
```

---

## Future Enhancements

Planned features:
1. **Language Server Protocol (LSP)** integration for advanced navigation
2. **AI-powered code suggestions** using LLM
3. **Automatic test generation**
4. **Code smell detection**
5. **Security vulnerability scanning**
6. **Performance profiling integration**
7. **Documentation generation**
8. **Refactoring recipes**

---

## Contributing

To add support for a new language:

1. Update `language_support.py` with language detection
2. Add formatter support in `formatters.py`
3. Implement syntax checking in `code_analysis.py`
4. Add language-specific patterns to `code_search.py`
5. Update documentation

---

## License

Part of the AI Assistant project. See main LICENSE file.
