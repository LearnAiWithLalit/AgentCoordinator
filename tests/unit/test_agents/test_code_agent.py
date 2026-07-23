"""Tests for Code Agent."""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any


@pytest.mark.unit
class TestCodeAgent:
    """Test Code Agent implementation."""

    @pytest.fixture
    def code_agent_config(self, temp_dir: Path) -> Dict[str, Any]:
        """Code agent configuration for testing."""
        return {
            "name": "code",
            "workspace": str(temp_dir),
            "max_file_size": 1024 * 1024,  # 1MB
            "allowed_extensions": [".py", ".js", ".ts", ".md"],
        }

    @pytest.mark.asyncio
    async def test_agent_initialization(self, code_agent_config):
        """Test code agent initialization."""
        from src.agents.code_agent import CodeAgent

        agent = CodeAgent(code_agent_config)
        assert agent.name == "code"
        assert agent.workspace == Path(code_agent_config["workspace"])

    @pytest.mark.asyncio
    async def test_read_file(self, code_agent_config, sample_code_file: Path):
        """Test reading a file."""
        from src.agents.code_agent import CodeAgent

        code_agent_config["workspace"] = str(sample_code_file.parent)
        agent = CodeAgent(code_agent_config)

        content = await agent.read_file(sample_code_file)
        assert content is not None
        assert "hello_world" in content

    @pytest.mark.asyncio
    async def test_write_file(self, code_agent_config, temp_dir: Path):
        """Test writing to a file."""
        from src.agents.code_agent import CodeAgent

        agent = CodeAgent(code_agent_config)
        test_file = temp_dir / "test_write.py"

        content = "def test(): pass"
        await agent.write_file(test_file, content)

        assert test_file.exists()
        assert test_file.read_text().strip() == content.strip()

    @pytest.mark.asyncio
    async def test_search_code(self, code_agent_config, sample_project: Path):
        """Test code search functionality."""
        from src.agents.code_agent import CodeAgent

        code_agent_config["workspace"] = str(sample_project)
        agent = CodeAgent(code_agent_config)

        # Search for pattern
        results = await agent.search_code("def main")
        assert len(results) > 0

    @pytest.mark.asyncio
    async def test_list_files(self, code_agent_config, sample_project: Path):
        """Test listing files in workspace."""
        from src.agents.code_agent import CodeAgent

        code_agent_config["workspace"] = str(sample_project)
        agent = CodeAgent(code_agent_config)

        files = await agent.list_files()
        assert len(files) > 0
        assert any("main.py" in str(f) for f in files)

    @pytest.mark.asyncio
    async def test_syntax_check(self, code_agent_config):
        """Test syntax checking."""
        from src.agents.code_agent import CodeAgent

        agent = CodeAgent(code_agent_config)

        # Valid Python
        valid = "def test(): pass"
        is_valid = await agent.check_syntax(valid, "python")
        assert is_valid is True

        # Invalid Python
        invalid = "def test( pass"
        is_valid = await agent.check_syntax(invalid, "python")
        assert is_valid is False

    @pytest.mark.asyncio
    async def test_git_status(self, code_agent_config, temp_dir: Path):
        """Test getting git status."""
        from src.agents.code_agent import CodeAgent

        # Initialize git repo
        import subprocess
        subprocess.run(["git", "init"], cwd=temp_dir, check=True)

        code_agent_config["workspace"] = str(temp_dir)
        agent = CodeAgent(code_agent_config)

        status = await agent.git_status()
        assert status is not None

    @pytest.mark.asyncio
    async def test_apply_edit(self, code_agent_config, sample_code_file: Path):
        """Test applying edits to a file."""
        from src.agents.code_agent import CodeAgent

        code_agent_config["workspace"] = str(sample_code_file.parent)
        agent = CodeAgent(code_agent_config)

        original_content = sample_code_file.read_text()

        # Apply edit
        await agent.apply_edit(
            sample_code_file,
            old_text="hello_world",
            new_text="hello_universe"
        )

        new_content = sample_code_file.read_text()
        assert "hello_universe" in new_content
        assert "hello_world" not in new_content

    @pytest.mark.asyncio
    async def test_file_size_limit(self, code_agent_config, temp_dir: Path):
        """Test file size limit enforcement."""
        from src.agents.code_agent import CodeAgent

        code_agent_config["max_file_size"] = 100  # Very small limit
        agent = CodeAgent(code_agent_config)

        large_file = temp_dir / "large.py"
        large_file.write_text("x" * 1000)  # Larger than limit

        with pytest.raises(Exception):  # Should raise error
            await agent.read_file(large_file)

    @pytest.mark.asyncio
    async def test_allowed_extensions(self, code_agent_config, temp_dir: Path):
        """Test allowed file extensions."""
        from src.agents.code_agent import CodeAgent

        agent = CodeAgent(code_agent_config)

        # Allowed extension
        py_file = temp_dir / "test.py"
        py_file.write_text("pass")
        content = await agent.read_file(py_file)
        assert content is not None

        # Disallowed extension
        exe_file = temp_dir / "test.exe"
        exe_file.write_text("binary")

        with pytest.raises(Exception):  # Should raise error
            await agent.read_file(exe_file)
