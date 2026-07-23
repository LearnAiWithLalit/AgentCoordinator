"""Language-specific support and detection."""

import asyncio
import logging
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


class LanguageSupport:
    """Language-specific utilities and project intelligence."""

    def __init__(self, workspace_dir: Path):
        """Initialize language support.

        Args:
            workspace_dir: Base workspace directory
        """
        self.workspace_dir = workspace_dir

    async def analyze_project(self) -> dict[str, Any]:
        """Analyze project to detect type, dependencies, and structure.

        Returns:
            Dictionary with project analysis
        """
        try:
            project_type = await self._detect_project_type()
            config_files = await self._find_config_files()
            stats = await self._get_project_stats()

            return {
                "success": True,
                "project_type": project_type,
                "config_files": config_files,
                "stats": stats,
            }

        except Exception as e:
            logger.error(f"Project analysis error: {e}")
            return {"success": False, "error": str(e)}

    async def _detect_project_type(self) -> dict[str, Any]:
        """Detect project type and framework.

        Returns:
            Project type information
        """
        types = []

        # Check for common project markers
        markers = {
            "python": ["setup.py", "pyproject.toml", "requirements.txt", "Pipfile"],
            "node": ["package.json", "node_modules"],
            "rust": ["Cargo.toml", "Cargo.lock"],
            "go": ["go.mod", "go.sum"],
            "ruby": ["Gemfile", "Rakefile"],
            "java": ["pom.xml", "build.gradle"],
            "dotnet": [".csproj", ".sln"],
        }

        for lang, files in markers.items():
            for file in files:
                if (self.workspace_dir / file).exists():
                    types.append(lang)
                    break

        return {
            "languages": list(set(types)),
            "primary": types[0] if types else "unknown",
        }

    async def _find_config_files(self) -> list[str]:
        """Find configuration files in project.

        Returns:
            List of config file paths
        """
        config_patterns = [
            "*.json",
            "*.toml",
            "*.yaml",
            "*.yml",
            "*.ini",
            "*.cfg",
            ".env*",
            "Makefile",
            "Dockerfile",
            ".gitignore",
        ]

        config_files = []
        for pattern in config_patterns:
            for file in self.workspace_dir.glob(pattern):
                if file.is_file():
                    config_files.append(str(file.relative_to(self.workspace_dir)))

        return sorted(config_files)

    async def _get_project_stats(self) -> dict[str, Any]:
        """Get project statistics.

        Returns:
            Project statistics
        """
        stats = {
            "total_files": 0,
            "total_lines": 0,
            "by_language": {},
        }

        language_extensions = {
            "python": [".py"],
            "javascript": [".js", ".jsx"],
            "typescript": [".ts", ".tsx"],
            "go": [".go"],
            "rust": [".rs"],
            "java": [".java"],
            "c": [".c", ".h"],
            "cpp": [".cpp", ".hpp", ".cc"],
            "ruby": [".rb"],
            "php": [".php"],
        }

        # Reverse map: extension -> language
        ext_to_lang = {}
        for lang, exts in language_extensions.items():
            for ext in exts:
                ext_to_lang[ext] = lang

        # Count files and lines
        for file in self.workspace_dir.rglob("*"):
            if not file.is_file():
                continue

            # Skip hidden files and directories
            if any(part.startswith(".") for part in file.parts):
                continue

            ext = file.suffix.lower()
            lang = ext_to_lang.get(ext, "other")

            try:
                content = await asyncio.to_thread(
                    file.read_text, encoding="utf-8", errors="ignore"
                )
                lines = len(content.splitlines())

                stats["total_files"] += 1
                stats["total_lines"] += lines

                if lang not in stats["by_language"]:
                    stats["by_language"][lang] = {"files": 0, "lines": 0}

                stats["by_language"][lang]["files"] += 1
                stats["by_language"][lang]["lines"] += lines

            except Exception:
                continue

        return stats

    async def detect_test_framework(self) -> dict[str, Any]:
        """Detect test framework used in project.

        Returns:
            Test framework information
        """
        frameworks = []

        # Python test frameworks
        if (self.workspace_dir / "pytest.ini").exists() or \
           any((self.workspace_dir / "tests").glob("test_*.py")):
            frameworks.append({"name": "pytest", "language": "python"})

        if (self.workspace_dir / "tox.ini").exists():
            frameworks.append({"name": "tox", "language": "python"})

        # JavaScript test frameworks
        package_json = self.workspace_dir / "package.json"
        if package_json.exists():
            try:
                import json
                content = await asyncio.to_thread(
                    package_json.read_text, encoding="utf-8"
                )
                data = json.loads(content)
                deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}

                if "jest" in deps:
                    frameworks.append({"name": "jest", "language": "javascript"})
                if "mocha" in deps:
                    frameworks.append({"name": "mocha", "language": "javascript"})
                if "vitest" in deps:
                    frameworks.append({"name": "vitest", "language": "javascript"})
            except Exception:
                pass

        return {
            "success": True,
            "frameworks": frameworks,
            "has_tests": len(frameworks) > 0,
        }

    async def suggest_next_files(
        self, current_files: list[str], context: str
    ) -> dict[str, Any]:
        """Suggest relevant files based on current context.

        Args:
            current_files: Files currently being worked on
            context: Context description

        Returns:
            File suggestions
        """
        suggestions = []

        # If working on a module, suggest test file
        for file in current_files:
            if file.endswith(".py") and not file.startswith("test_"):
                test_file = f"test_{Path(file).name}"
                test_path = self.workspace_dir / "tests" / test_file
                if test_path.exists():
                    suggestions.append({
                        "file": str(test_path.relative_to(self.workspace_dir)),
                        "reason": "Corresponding test file",
                    })

        return {
            "success": True,
            "suggestions": suggestions,
        }

    async def get_language_info(self, language: str) -> dict[str, Any]:
        """Get information about a programming language.

        Args:
            language: Language name

        Returns:
            Language information
        """
        info = {
            "python": {
                "extensions": [".py"],
                "formatter": "black",
                "linter": "pylint",
                "test_framework": "pytest",
                "package_manager": "pip",
            },
            "javascript": {
                "extensions": [".js", ".jsx"],
                "formatter": "prettier",
                "linter": "eslint",
                "test_framework": "jest",
                "package_manager": "npm",
            },
            "typescript": {
                "extensions": [".ts", ".tsx"],
                "formatter": "prettier",
                "linter": "eslint",
                "test_framework": "jest",
                "package_manager": "npm",
            },
            "go": {
                "extensions": [".go"],
                "formatter": "gofmt",
                "linter": "golint",
                "test_framework": "go test",
                "package_manager": "go mod",
            },
            "rust": {
                "extensions": [".rs"],
                "formatter": "rustfmt",
                "linter": "clippy",
                "test_framework": "cargo test",
                "package_manager": "cargo",
            },
        }

        return {
            "success": True,
            "language": language,
            "info": info.get(language.lower(), {}),
        }
