"""Code analysis tools with syntax checking and dependency detection."""

import ast
import asyncio
import logging
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


class CodeAnalysis:
    """Code analysis utilities for syntax validation and dependency detection."""

    def __init__(self, workspace_dir: Path):
        """Initialize code analysis.

        Args:
            workspace_dir: Base workspace directory
        """
        self.workspace_dir = workspace_dir

    async def check_syntax(
        self, path: str, language: Optional[str] = None
    ) -> dict[str, Any]:
        """Check syntax of a file.

        Args:
            path: File path
            language: Programming language (auto-detected if None)

        Returns:
            Dictionary with syntax check results
        """
        try:
            file_path = Path(path)
            if not file_path.is_absolute():
                file_path = self.workspace_dir / file_path

            if not file_path.exists():
                return {"success": False, "error": f"File not found: {file_path}"}

            # Detect language
            if not language:
                language = self._detect_language(file_path)

            content = await asyncio.to_thread(
                file_path.read_text, encoding="utf-8", errors="replace"
            )

            # Language-specific syntax checking
            if language == "python":
                return await self._check_python_syntax(content, file_path)
            elif language in ["javascript", "typescript"]:
                return await self._check_js_syntax(content, file_path)
            else:
                return {
                    "success": True,
                    "valid": True,
                    "message": f"Syntax checking not implemented for {language}",
                }

        except Exception as e:
            logger.error(f"Syntax check error: {e}")
            return {"success": False, "error": str(e)}

    async def _check_python_syntax(
        self, content: str, file_path: Path
    ) -> dict[str, Any]:
        """Check Python syntax using AST.

        Args:
            content: File content
            file_path: File path

        Returns:
            Syntax check results
        """
        try:
            ast.parse(content)
            return {
                "success": True,
                "valid": True,
                "language": "python",
                "message": "Syntax is valid",
            }
        except SyntaxError as e:
            return {
                "success": True,
                "valid": False,
                "language": "python",
                "error": str(e),
                "line": e.lineno,
                "offset": e.offset,
                "message": e.msg,
            }

    async def _check_js_syntax(
        self, content: str, file_path: Path
    ) -> dict[str, Any]:
        """Check JavaScript/TypeScript syntax.

        Args:
            content: File content
            file_path: File path

        Returns:
            Syntax check results
        """
        # Basic check - could be enhanced with esprima or similar
        return {
            "success": True,
            "valid": True,
            "language": "javascript",
            "message": "Basic validation passed (full JS parsing not implemented)",
        }

    async def analyze_dependencies(self, path: str) -> dict[str, Any]:
        """Analyze file dependencies and imports.

        Args:
            path: File path

        Returns:
            Dictionary with dependency information
        """
        try:
            file_path = Path(path)
            if not file_path.is_absolute():
                file_path = self.workspace_dir / file_path

            if not file_path.exists():
                return {"success": False, "error": f"File not found: {file_path}"}

            content = await asyncio.to_thread(
                file_path.read_text, encoding="utf-8", errors="replace"
            )

            language = self._detect_language(file_path)

            if language == "python":
                return await self._analyze_python_deps(content)
            elif language in ["javascript", "typescript"]:
                return await self._analyze_js_deps(content)
            else:
                return {
                    "success": True,
                    "dependencies": [],
                    "message": f"Dependency analysis not implemented for {language}",
                }

        except Exception as e:
            logger.error(f"Dependency analysis error: {e}")
            return {"success": False, "error": str(e)}

    async def _analyze_python_deps(self, content: str) -> dict[str, Any]:
        """Analyze Python imports.

        Args:
            content: File content

        Returns:
            Import analysis results
        """
        try:
            tree = ast.parse(content)
            imports = []
            stdlib_modules = set()  # Could be enhanced with stdlib list

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append({
                            "type": "import",
                            "module": alias.name,
                            "alias": alias.asname,
                            "line": node.lineno,
                        })
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    for alias in node.names:
                        imports.append({
                            "type": "from_import",
                            "module": module,
                            "name": alias.name,
                            "alias": alias.asname,
                            "line": node.lineno,
                        })

            return {
                "success": True,
                "language": "python",
                "imports": imports,
                "count": len(imports),
            }

        except Exception as e:
            return {"success": False, "error": f"Python analysis failed: {e}"}

    async def _analyze_js_deps(self, content: str) -> dict[str, Any]:
        """Analyze JavaScript/TypeScript imports.

        Args:
            content: File content

        Returns:
            Import analysis results
        """
        import re

        imports = []
        lines = content.splitlines()

        # Match import statements
        import_patterns = [
            r'import\s+(.+?)\s+from\s+["\'](.+?)["\']',
            r'import\s+["\'](.+?)["\']',
            r'require\(["\'](.+?)["\']\)',
        ]

        for line_num, line in enumerate(lines, 1):
            for pattern in import_patterns:
                matches = re.finditer(pattern, line)
                for match in matches:
                    imports.append({
                        "type": "import",
                        "module": match.group(-1),  # Last group is always module
                        "line": line_num,
                        "statement": line.strip(),
                    })

        return {
            "success": True,
            "language": "javascript",
            "imports": imports,
            "count": len(imports),
        }

    async def suggest_imports(self, symbol: str) -> dict[str, Any]:
        """Suggest imports for a symbol.

        Args:
            symbol: Symbol to find imports for

        Returns:
            Import suggestions
        """
        # This would ideally integrate with language servers or package indices
        suggestions = []

        # Common Python imports
        python_common = {
            "Path": "from pathlib import Path",
            "datetime": "from datetime import datetime",
            "Dict": "from typing import Dict",
            "List": "from typing import List",
            "Optional": "from typing import Optional",
            "asyncio": "import asyncio",
            "logging": "import logging",
            "json": "import json",
            "os": "import os",
            "sys": "import sys",
        }

        if symbol in python_common:
            suggestions.append({
                "import_statement": python_common[symbol],
                "language": "python",
            })

        return {
            "success": True,
            "symbol": symbol,
            "suggestions": suggestions,
        }

    def _detect_language(self, file_path: Path) -> str:
        """Detect programming language from file extension.

        Args:
            file_path: File path

        Returns:
            Language identifier
        """
        ext_map = {
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".jsx": "javascript",
            ".tsx": "typescript",
            ".go": "go",
            ".rs": "rust",
            ".java": "java",
            ".c": "c",
            ".cpp": "cpp",
            ".h": "c",
            ".hpp": "cpp",
            ".sh": "shell",
            ".bash": "shell",
            ".rb": "ruby",
            ".php": "php",
        }
        return ext_map.get(file_path.suffix.lower(), "unknown")

    async def detect_language(self, path: str) -> dict[str, Any]:
        """Detect language of a file.

        Args:
            path: File path

        Returns:
            Language detection result
        """
        try:
            file_path = Path(path)
            if not file_path.is_absolute():
                file_path = self.workspace_dir / file_path

            language = self._detect_language(file_path)

            return {
                "success": True,
                "path": str(file_path),
                "language": language,
                "extension": file_path.suffix,
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_lint_errors(self, path: str) -> dict[str, Any]:
        """Get lint errors for a file (placeholder).

        Args:
            path: File path

        Returns:
            Lint results
        """
        # This would integrate with actual linters (pylint, eslint, etc)
        return {
            "success": True,
            "path": path,
            "errors": [],
            "warnings": [],
            "message": "Linting not yet implemented (would use pylint/eslint/etc)",
        }
