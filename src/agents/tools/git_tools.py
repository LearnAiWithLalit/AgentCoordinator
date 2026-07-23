"""Git integration tools."""

import asyncio
import logging
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


class GitTools:
    """Git integration utilities."""

    def __init__(self, workspace_dir: Path):
        """Initialize git tools.

        Args:
            workspace_dir: Base workspace directory (git repo root)
        """
        self.workspace_dir = workspace_dir

    async def _run_git(self, *args: str) -> tuple[bool, str]:
        """Run git command.

        Args:
            *args: Git command arguments

        Returns:
            Tuple of (success, output)
        """
        try:
            process = await asyncio.create_subprocess_exec(
                "git",
                *args,
                cwd=str(self.workspace_dir),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await process.communicate()
            output = stdout.decode() if stdout else stderr.decode()

            return process.returncode == 0, output

        except Exception as e:
            logger.error(f"Git command failed: {e}")
            return False, str(e)

    async def git_status(self) -> dict[str, Any]:
        """Get git working tree status.

        Returns:
            Dictionary with status information
        """
        success, output = await self._run_git("status", "--porcelain")

        if not success:
            return {
                "success": False,
                "error": "Not a git repository or git not available",
            }

        # Parse porcelain output
        files = {"modified": [], "added": [], "deleted": [], "untracked": []}

        for line in output.strip().splitlines():
            if not line:
                continue

            status = line[:2]
            filepath = line[3:]

            if status == "??":
                files["untracked"].append(filepath)
            elif "M" in status:
                files["modified"].append(filepath)
            elif "A" in status:
                files["added"].append(filepath)
            elif "D" in status:
                files["deleted"].append(filepath)

        return {
            "success": True,
            "files": files,
            "has_changes": any(len(v) > 0 for v in files.values()),
        }

    async def git_diff(
        self, path: Optional[str] = None, staged: bool = False
    ) -> dict[str, Any]:
        """Show git diff for changes.

        Args:
            path: Specific file path (None for all)
            staged: Show staged changes

        Returns:
            Dictionary with diff output
        """
        args = ["diff"]
        if staged:
            args.append("--staged")
        if path:
            args.append(path)

        success, output = await self._run_git(*args)

        return {
            "success": success,
            "diff": output,
            "has_changes": bool(output.strip()),
        }

    async def git_commit(
        self, message: str, files: Optional[list[str]] = None
    ) -> dict[str, Any]:
        """Commit changes to git.

        Args:
            message: Commit message
            files: Specific files to commit (None for all staged)

        Returns:
            Dictionary with commit result
        """
        try:
            # Stage files if specified
            if files:
                for file in files:
                    success, output = await self._run_git("add", file)
                    if not success:
                        return {
                            "success": False,
                            "error": f"Failed to stage {file}: {output}",
                        }

            # Commit
            success, output = await self._run_git("commit", "-m", message)

            if not success:
                return {"success": False, "error": output}

            return {
                "success": True,
                "message": "Changes committed successfully",
                "output": output,
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def git_log(self, n: int = 10) -> dict[str, Any]:
        """Get recent commit log.

        Args:
            n: Number of commits to show

        Returns:
            Dictionary with commit log
        """
        success, output = await self._run_git(
            "log",
            f"-{n}",
            "--pretty=format:%H|%an|%ae|%ad|%s",
            "--date=iso",
        )

        if not success:
            return {"success": False, "error": "Failed to get log"}

        commits = []
        for line in output.strip().splitlines():
            if not line:
                continue

            parts = line.split("|")
            if len(parts) >= 5:
                commits.append({
                    "hash": parts[0],
                    "author": parts[1],
                    "email": parts[2],
                    "date": parts[3],
                    "message": parts[4],
                })

        return {
            "success": True,
            "commits": commits,
            "count": len(commits),
        }

    async def git_blame(
        self, path: str, line: Optional[int] = None
    ) -> dict[str, Any]:
        """Get git blame for file.

        Args:
            path: File path
            line: Specific line number

        Returns:
            Dictionary with blame information
        """
        args = ["blame", path, "--line-porcelain"]
        if line:
            args.extend(["-L", f"{line},{line}"])

        success, output = await self._run_git(*args)

        if not success:
            return {"success": False, "error": "Blame failed"}

        # Parse blame output (simplified)
        return {
            "success": True,
            "path": path,
            "blame": output,
        }

    async def is_git_repo(self) -> bool:
        """Check if workspace is a git repository.

        Returns:
            True if git repo
        """
        success, _ = await self._run_git("rev-parse", "--git-dir")
        return success

    async def get_branch(self) -> dict[str, Any]:
        """Get current git branch.

        Returns:
            Dictionary with branch info
        """
        success, output = await self._run_git("branch", "--show-current")

        return {
            "success": success,
            "branch": output.strip() if success else None,
        }
