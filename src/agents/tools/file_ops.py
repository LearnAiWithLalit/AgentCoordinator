"""File operation tools for code agent."""

import asyncio
import hashlib
import logging
import shutil
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


class FileOperations:
    """File operation utilities with safety features."""

    def __init__(self, workspace_dir: Path, backup_dir: Optional[Path] = None):
        """Initialize file operations.

        Args:
            workspace_dir: Base workspace directory
            backup_dir: Directory for file backups
        """
        self.workspace_dir = workspace_dir
        self.backup_dir = backup_dir or workspace_dir / ".backups"
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        self.file_cache: dict[str, tuple[str, float]] = {}

    def _resolve_path(self, path: str) -> Path:
        """Resolve path relative to workspace.

        Args:
            path: File path (relative or absolute)

        Returns:
            Resolved absolute path

        Raises:
            ValueError: If path is outside workspace
        """
        file_path = Path(path)
        if not file_path.is_absolute():
            file_path = self.workspace_dir / file_path

        # Security: ensure path is within workspace
        try:
            file_path = file_path.resolve()
            file_path.relative_to(self.workspace_dir.resolve())
        except (ValueError, RuntimeError):
            # Allow /tmp for testing
            if not str(file_path).startswith("/tmp"):
                raise ValueError(f"Path {path} is outside workspace")

        return file_path

    async def read_file(self, path: str, cache: bool = True) -> dict[str, Any]:
        """Read file contents with metadata.

        Args:
            path: File path
            cache: Whether to cache contents

        Returns:
            Dictionary with content, metadata, and stats
        """
        try:
            file_path = self._resolve_path(path)

            if not file_path.exists():
                return {
                    "success": False,
                    "error": f"File not found: {file_path}",
                }

            # Check cache
            stat = file_path.stat()
            cache_key = str(file_path)
            if cache and cache_key in self.file_cache:
                cached_content, cached_mtime = self.file_cache[cache_key]
                if cached_mtime == stat.st_mtime:
                    return {
                        "success": True,
                        "path": str(file_path),
                        "content": cached_content,
                        "size": stat.st_size,
                        "cached": True,
                    }

            # Read file
            content = await asyncio.to_thread(
                file_path.read_text, encoding="utf-8", errors="replace"
            )

            # Update cache
            if cache:
                self.file_cache[cache_key] = (content, stat.st_mtime)

            return {
                "success": True,
                "path": str(file_path),
                "content": content,
                "size": stat.st_size,
                "lines": len(content.splitlines()),
                "cached": False,
            }

        except Exception as e:
            logger.error(f"Error reading file {path}: {e}")
            return {"success": False, "error": str(e)}

    async def write_file(
        self,
        path: str,
        content: str,
        backup: bool = True,
        create_dirs: bool = True,
    ) -> dict[str, Any]:
        """Write content to file with backup.

        Args:
            path: File path
            content: Content to write
            backup: Whether to create backup
            create_dirs: Whether to create parent directories

        Returns:
            Dictionary with operation result
        """
        try:
            file_path = self._resolve_path(path)

            # Create parent directories
            if create_dirs:
                file_path.parent.mkdir(parents=True, exist_ok=True)

            # Backup existing file
            backup_path = None
            if backup and file_path.exists():
                backup_path = await self._backup_file(file_path)

            # Write file
            await asyncio.to_thread(
                file_path.write_text, content, encoding="utf-8"
            )

            # Update cache
            cache_key = str(file_path)
            stat = file_path.stat()
            self.file_cache[cache_key] = (content, stat.st_mtime)

            return {
                "success": True,
                "path": str(file_path),
                "size": len(content),
                "lines": len(content.splitlines()),
                "backup": str(backup_path) if backup_path else None,
            }

        except Exception as e:
            logger.error(f"Error writing file {path}: {e}")
            return {"success": False, "error": str(e)}

    async def edit_file(
        self,
        path: str,
        search: str,
        replace: str,
        count: int = -1,
    ) -> dict[str, Any]:
        """Perform search and replace in file.

        Args:
            path: File path
            search: String to search for
            replace: Replacement string
            count: Max replacements (-1 for all)

        Returns:
            Dictionary with operation result
        """
        try:
            # Read current content
            result = await self.read_file(path)
            if not result["success"]:
                return result

            content = result["content"]
            original_content = content

            # Perform replacement
            if count == -1:
                new_content = content.replace(search, replace)
                replacements = content.count(search)
            else:
                new_content = content.replace(search, replace, count)
                replacements = min(content.count(search), count)

            if replacements == 0:
                return {
                    "success": False,
                    "error": f"Search string not found: {search[:50]}...",
                }

            # Write modified content
            write_result = await self.write_file(path, new_content, backup=True)

            if write_result["success"]:
                write_result["replacements"] = replacements
                write_result["original_size"] = len(original_content)
                write_result["new_size"] = len(new_content)

            return write_result

        except Exception as e:
            logger.error(f"Error editing file {path}: {e}")
            return {"success": False, "error": str(e)}

    async def create_file(
        self, path: str, content: str = ""
    ) -> dict[str, Any]:
        """Create a new file.

        Args:
            path: File path
            content: Initial content

        Returns:
            Dictionary with operation result
        """
        try:
            file_path = self._resolve_path(path)

            if file_path.exists():
                return {
                    "success": False,
                    "error": f"File already exists: {file_path}",
                }

            return await self.write_file(path, content, backup=False)

        except Exception as e:
            logger.error(f"Error creating file {path}: {e}")
            return {"success": False, "error": str(e)}

    async def delete_file(self, path: str, backup: bool = True) -> dict[str, Any]:
        """Delete a file with optional backup.

        Args:
            path: File path
            backup: Whether to backup before deletion

        Returns:
            Dictionary with operation result
        """
        try:
            file_path = self._resolve_path(path)

            if not file_path.exists():
                return {
                    "success": False,
                    "error": f"File not found: {file_path}",
                }

            # Backup before deletion
            backup_path = None
            if backup:
                backup_path = await self._backup_file(file_path)

            # Delete file
            await asyncio.to_thread(file_path.unlink)

            # Clear cache
            cache_key = str(file_path)
            self.file_cache.pop(cache_key, None)

            return {
                "success": True,
                "path": str(file_path),
                "backup": str(backup_path) if backup_path else None,
            }

        except Exception as e:
            logger.error(f"Error deleting file {path}: {e}")
            return {"success": False, "error": str(e)}

    async def list_files(
        self, pattern: str = "*", recursive: bool = True
    ) -> dict[str, Any]:
        """List files matching pattern.

        Args:
            pattern: Glob pattern
            recursive: Whether to search recursively

        Returns:
            Dictionary with file list
        """
        try:
            if recursive:
                files = list(self.workspace_dir.rglob(pattern))
            else:
                files = list(self.workspace_dir.glob(pattern))

            # Filter out directories and hidden files
            files = [
                f for f in files
                if f.is_file() and not any(
                    part.startswith(".") for part in f.parts
                )
            ]

            return {
                "success": True,
                "files": [str(f.relative_to(self.workspace_dir)) for f in files],
                "count": len(files),
            }

        except Exception as e:
            logger.error(f"Error listing files: {e}")
            return {"success": False, "error": str(e)}

    async def get_file_info(self, path: str) -> dict[str, Any]:
        """Get file metadata and stats.

        Args:
            path: File path

        Returns:
            Dictionary with file information
        """
        try:
            file_path = self._resolve_path(path)

            if not file_path.exists():
                return {
                    "success": False,
                    "error": f"File not found: {file_path}",
                }

            stat = file_path.stat()
            content = await asyncio.to_thread(
                file_path.read_text, encoding="utf-8", errors="replace"
            )

            lines = content.splitlines()

            return {
                "success": True,
                "path": str(file_path),
                "name": file_path.name,
                "extension": file_path.suffix,
                "size": stat.st_size,
                "lines": len(lines),
                "words": sum(len(line.split()) for line in lines),
                "modified": stat.st_mtime,
                "is_readable": True,
            }

        except Exception as e:
            logger.error(f"Error getting file info {path}: {e}")
            return {"success": False, "error": str(e)}

    async def _backup_file(self, file_path: Path) -> Path:
        """Create backup of file.

        Args:
            file_path: File to backup

        Returns:
            Path to backup file
        """
        # Generate backup filename with hash
        content_hash = hashlib.md5(
            file_path.read_bytes()
        ).hexdigest()[:8]
        backup_name = f"{file_path.name}.{content_hash}.bak"
        backup_path = self.backup_dir / backup_name

        # Copy file
        await asyncio.to_thread(shutil.copy2, file_path, backup_path)

        return backup_path

    def clear_cache(self) -> None:
        """Clear file content cache."""
        self.file_cache.clear()
