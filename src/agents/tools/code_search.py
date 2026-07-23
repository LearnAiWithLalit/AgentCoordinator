"""Code search and navigation tools."""

import asyncio
import logging
import re
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


class CodeSearch:
    """Code search utilities with pattern matching and navigation."""

    def __init__(self, workspace_dir: Path):
        """Initialize code search.

        Args:
            workspace_dir: Base workspace directory
        """
        self.workspace_dir = workspace_dir
        self.search_cache: dict[str, list[dict[str, Any]]] = {}

    async def search_code(
        self,
        pattern: str,
        file_pattern: str = "*",
        regex: bool = False,
        case_sensitive: bool = False,
        max_results: int = 100,
    ) -> dict[str, Any]:
        """Search for code patterns.

        Args:
            pattern: Search pattern (text or regex)
            file_pattern: File glob pattern
            regex: Whether pattern is regex
            case_sensitive: Whether search is case-sensitive
            max_results: Maximum results to return

        Returns:
            Dictionary with search results
        """
        try:
            results = []
            flags = 0 if case_sensitive else re.IGNORECASE

            # Compile pattern if regex
            if regex:
                try:
                    compiled_pattern = re.compile(pattern, flags)
                except re.error as e:
                    return {"success": False, "error": f"Invalid regex: {e}"}
            else:
                if not case_sensitive:
                    pattern = pattern.lower()

            # Search files
            for file_path in self.workspace_dir.rglob(file_pattern):
                if not file_path.is_file():
                    continue

                # Skip binary and hidden files
                if any(part.startswith(".") for part in file_path.parts):
                    continue

                try:
                    content = await asyncio.to_thread(
                        file_path.read_text, encoding="utf-8", errors="ignore"
                    )
                    
                    lines = content.splitlines()
                    
                    for line_num, line in enumerate(lines, 1):
                        if regex:
                            match = compiled_pattern.search(line)
                            if match:
                                results.append({
                                    "file": str(file_path.relative_to(self.workspace_dir)),
                                    "line": line_num,
                                    "content": line.strip(),
                                    "match": match.group(),
                                })
                        else:
                            search_line = line if case_sensitive else line.lower()
                            if pattern in search_line:
                                results.append({
                                    "file": str(file_path.relative_to(self.workspace_dir)),
                                    "line": line_num,
                                    "content": line.strip(),
                                })

                        if len(results) >= max_results:
                            break

                except Exception as e:
                    logger.debug(f"Skipping file {file_path}: {e}")
                    continue

                if len(results) >= max_results:
                    break

            return {
                "success": True,
                "pattern": pattern,
                "results": results,
                "count": len(results),
                "truncated": len(results) >= max_results,
            }

        except Exception as e:
            logger.error(f"Search error: {e}")
            return {"success": False, "error": str(e)}

    async def find_definition(
        self, symbol: str, file_pattern: str = "*.py"
    ) -> dict[str, Any]:
        """Find definition of a symbol (function, class, etc).

        Args:
            symbol: Symbol name to find
            file_pattern: File pattern to search

        Returns:
            Dictionary with definition locations
        """
        try:
            # Common definition patterns
            patterns = [
                rf"^def\s+{symbol}\s*\(",  # Python function
                rf"^class\s+{symbol}\s*[\(:]",  # Python class
                rf"^async\s+def\s+{symbol}\s*\(",  # Async function
                rf"function\s+{symbol}\s*\(",  # JavaScript function
                rf"class\s+{symbol}\s*\{{",  # JavaScript class
                rf"const\s+{symbol}\s*=",  # Const definition
                rf"let\s+{symbol}\s*=",  # Let definition
                rf"var\s+{symbol}\s*=",  # Var definition
            ]

            results = []
            for pattern in patterns:
                search_result = await self.search_code(
                    pattern, file_pattern, regex=True, max_results=50
                )
                if search_result["success"]:
                    results.extend(search_result["results"])

            return {
                "success": True,
                "symbol": symbol,
                "definitions": results,
                "count": len(results),
            }

        except Exception as e:
            logger.error(f"Find definition error: {e}")
            return {"success": False, "error": str(e)}

    async def find_references(
        self, symbol: str, file_pattern: str = "*"
    ) -> dict[str, Any]:
        """Find all references to a symbol.

        Args:
            symbol: Symbol name
            file_pattern: File pattern to search

        Returns:
            Dictionary with reference locations
        """
        try:
            # Search for symbol usage
            result = await self.search_code(
                rf"\b{symbol}\b",
                file_pattern,
                regex=True,
                max_results=200,
            )

            if result["success"]:
                return {
                    "success": True,
                    "symbol": symbol,
                    "references": result["results"],
                    "count": result["count"],
                }

            return result

        except Exception as e:
            logger.error(f"Find references error: {e}")
            return {"success": False, "error": str(e)}

    async def search_by_type(
        self, type_name: str, file_pattern: str = "*.py"
    ) -> dict[str, Any]:
        """Search for classes, functions, etc by type.

        Args:
            type_name: Type to search for (class, function, async, etc)
            file_pattern: File pattern to search

        Returns:
            Dictionary with found items
        """
        try:
            type_patterns = {
                "class": r"^class\s+(\w+)",
                "function": r"^def\s+(\w+)",
                "async": r"^async\s+def\s+(\w+)",
                "method": r"^\s+def\s+(\w+)",
                "const": r"^const\s+(\w+)",
                "import": r"^(?:from\s+\S+\s+)?import\s+(.+)",
            }

            pattern = type_patterns.get(type_name.lower())
            if not pattern:
                return {
                    "success": False,
                    "error": f"Unknown type: {type_name}",
                }

            result = await self.search_code(
                pattern, file_pattern, regex=True, max_results=200
            )

            if result["success"]:
                return {
                    "success": True,
                    "type": type_name,
                    "items": result["results"],
                    "count": result["count"],
                }

            return result

        except Exception as e:
            logger.error(f"Search by type error: {e}")
            return {"success": False, "error": str(e)}

    async def get_file_structure(self, path: str) -> dict[str, Any]:
        """Get file structure outline.

        Args:
            path: File path

        Returns:
            Dictionary with file structure
        """
        try:
            file_path = Path(path)
            if not file_path.is_absolute():
                file_path = self.workspace_dir / file_path

            if not file_path.exists():
                return {
                    "success": False,
                    "error": f"File not found: {file_path}",
                }

            content = await asyncio.to_thread(
                file_path.read_text, encoding="utf-8", errors="replace"
            )

            structure = []
            lines = content.splitlines()

            # Simple structure extraction (can be enhanced with AST)
            for line_num, line in enumerate(lines, 1):
                stripped = line.strip()
                indent = len(line) - len(line.lstrip())

                # Classes
                if stripped.startswith("class "):
                    class_name = stripped.split()[1].split("(")[0].rstrip(":")
                    structure.append({
                        "type": "class",
                        "name": class_name,
                        "line": line_num,
                        "indent": indent,
                    })

                # Functions
                elif stripped.startswith("def ") or stripped.startswith("async def "):
                    func_parts = stripped.split("(")[0].split()
                    func_name = func_parts[-1]
                    is_async = "async" in stripped
                    structure.append({
                        "type": "async_function" if is_async else "function",
                        "name": func_name,
                        "line": line_num,
                        "indent": indent,
                    })

            return {
                "success": True,
                "path": str(file_path),
                "structure": structure,
                "count": len(structure),
            }

        except Exception as e:
            logger.error(f"Get structure error: {e}")
            return {"success": False, "error": str(e)}

    def clear_cache(self) -> None:
        """Clear search cache."""
        self.search_cache.clear()
