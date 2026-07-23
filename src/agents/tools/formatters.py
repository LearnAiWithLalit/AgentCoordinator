"""Code formatting tools."""

import asyncio
import logging
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


class CodeFormatters:
    """Code formatting utilities."""

    def __init__(self, workspace_dir: Path):
        """Initialize code formatters.

        Args:
            workspace_dir: Base workspace directory
        """
        self.workspace_dir = workspace_dir

    async def format_code(
        self, path: str, formatter: Optional[str] = None
    ) -> dict[str, Any]:
        """Format code file.

        Args:
            path: File path
            formatter: Specific formatter (auto-detected if None)

        Returns:
            Format result
        """
        try:
            file_path = Path(path)
            if not file_path.is_absolute():
                file_path = self.workspace_dir / file_path

            if not file_path.exists():
                return {"success": False, "error": f"File not found: {file_path}"}

            # Detect formatter if not specified
            if not formatter:
                formatter = self._detect_formatter(file_path)

            if formatter == "black":
                return await self._format_with_black(file_path)
            elif formatter == "prettier":
                return await self._format_with_prettier(file_path)
            elif formatter == "gofmt":
                return await self._format_with_gofmt(file_path)
            elif formatter == "rustfmt":
                return await self._format_with_rustfmt(file_path)
            else:
                return {
                    "success": False,
                    "error": f"No formatter available for {formatter}",
                }

        except Exception as e:
            logger.error(f"Format error: {e}")
            return {"success": False, "error": str(e)}

    def _detect_formatter(self, file_path: Path) -> str:
        """Detect appropriate formatter for file.

        Args:
            file_path: File path

        Returns:
            Formatter name
        """
        ext_map = {
            ".py": "black",
            ".js": "prettier",
            ".jsx": "prettier",
            ".ts": "prettier",
            ".tsx": "prettier",
            ".json": "prettier",
            ".css": "prettier",
            ".html": "prettier",
            ".go": "gofmt",
            ".rs": "rustfmt",
        }
        return ext_map.get(file_path.suffix.lower(), "none")

    async def _run_formatter(
        self, command: list[str], file_path: Path
    ) -> dict[str, Any]:
        """Run formatter command.

        Args:
            command: Command to run
            file_path: File to format

        Returns:
            Format result
        """
        try:
            process = await asyncio.create_subprocess_exec(
                *command,
                str(file_path),
                cwd=str(self.workspace_dir),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await process.communicate()

            if process.returncode == 0:
                return {
                    "success": True,
                    "formatted": True,
                    "message": "File formatted successfully",
                }
            else:
                return {
                    "success": False,
                    "error": stderr.decode() if stderr else "Formatting failed",
                }

        except FileNotFoundError:
            return {
                "success": False,
                "error": f"Formatter {command[0]} not found. Please install it.",
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _format_with_black(self, file_path: Path) -> dict[str, Any]:
        """Format with black.

        Args:
            file_path: File to format

        Returns:
            Format result
        """
        return await self._run_formatter(["black", "-q"], file_path)

    async def _format_with_prettier(self, file_path: Path) -> dict[str, Any]:
        """Format with prettier.

        Args:
            file_path: File to format

        Returns:
            Format result
        """
        return await self._run_formatter(["prettier", "--write"], file_path)

    async def _format_with_gofmt(self, file_path: Path) -> dict[str, Any]:
        """Format with gofmt.

        Args:
            file_path: File to format

        Returns:
            Format result
        """
        return await self._run_formatter(["gofmt", "-w"], file_path)

    async def _format_with_rustfmt(self, file_path: Path) -> dict[str, Any]:
        """Format with rustfmt.

        Args:
            file_path: File to format

        Returns:
            Format result
        """
        return await self._run_formatter(["rustfmt"], file_path)

    async def check_formatter_available(self, formatter: str) -> bool:
        """Check if formatter is available.

        Args:
            formatter: Formatter name

        Returns:
            True if available
        """
        try:
            process = await asyncio.create_subprocess_exec(
                formatter,
                "--version",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await process.communicate()
            return process.returncode == 0
        except FileNotFoundError:
            return False
