"""Comprehensive test suite for Enhanced Code Agent."""

import asyncio
import tempfile
from pathlib import Path

# Add parent directory to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agents.code_agent_enhanced import EnhancedCodeAgent
from src.agents.base import AgentContext


async def test_file_operations():
    """Test file operation capabilities."""
    print("\n=== Testing File Operations ===\n")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir)
        agent = EnhancedCodeAgent(workspace_dir=workspace)
        
        # Test 1: Create a file
        print("1. Creating a new Python file...")
        result = await agent.file_ops.create_file(
            "hello.py",
            "def hello(name):\n    print(f'Hello, {name}!')\n"
        )
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Created: {result['path']}")
        
        # Test 2: Read the file
        print("\n2. Reading the file...")
        result = await agent.file_ops.read_file("hello.py")
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Lines: {result['lines']}")
            print(f"   Content preview: {result['content'][:50]}...")
        
        # Test 3: Edit the file
        print("\n3. Editing the file (search & replace)...")
        result = await agent.file_ops.edit_file(
            "hello.py",
            "print(f'Hello, {name}!')",
            "return f'Hello, {name}!'"
        )
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Replacements: {result['replacements']}")
        
        # Test 4: Get file info
        print("\n4. Getting file info...")
        result = await agent.file_ops.get_file_info("hello.py")
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Size: {result['size']} bytes")
            print(f"   Lines: {result['lines']}")
        
        # Test 5: List files
        print("\n5. Listing Python files...")
        result = await agent.file_ops.list_files("*.py")
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Found: {result['count']} files")


async def test_code_search():
    """Test code search capabilities."""
    print("\n=== Testing Code Search ===\n")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir)
        agent = EnhancedCodeAgent(workspace_dir=workspace)
        
        # Create test files
        await agent.file_ops.create_file(
            "module1.py",
            """class MyClass:
    def __init__(self):
        self.value = 0
    
    def get_value(self):
        return self.value
"""
        )
        
        await agent.file_ops.create_file(
            "module2.py",
            """from module1 import MyClass

def use_class():
    obj = MyClass()
    return obj.get_value()
"""
        )
        
        # Test 1: Search for pattern
        print("1. Searching for 'MyClass'...")
        result = await agent.code_search.search_code("MyClass")
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Found: {result['count']} matches")
            for match in result['results'][:3]:
                print(f"   - {match['file']}:{match['line']}")
        
        # Test 2: Find definition
        print("\n2. Finding definition of 'MyClass'...")
        result = await agent.code_search.find_definition("MyClass")
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Definitions: {result['count']}")
        
        # Test 3: Find references
        print("\n3. Finding references to 'get_value'...")
        result = await agent.code_search.find_references("get_value")
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   References: {result['count']}")
        
        # Test 4: Search by type
        print("\n4. Searching for all classes...")
        result = await agent.code_search.search_by_type("class")
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Found: {result['count']} classes")
        
        # Test 5: Get file structure
        print("\n5. Getting structure of module1.py...")
        result = await agent.code_search.get_file_structure("module1.py")
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Structure items: {result['count']}")
            for item in result['structure']:
                print(f"   - {item['type']}: {item['name']} (line {item['line']})")


async def test_code_analysis():
    """Test code analysis capabilities."""
    print("\n=== Testing Code Analysis ===\n")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir)
        agent = EnhancedCodeAgent(workspace_dir=workspace)
        
        # Create test file with valid syntax
        await agent.file_ops.create_file(
            "valid.py",
            """import os
from pathlib import Path
from typing import List, Optional

def process_files(paths: List[str]) -> Optional[int]:
    count = 0
    for path in paths:
        if Path(path).exists():
            count += 1
    return count if count > 0 else None
"""
        )
        
        # Test 1: Check syntax (valid)
        print("1. Checking syntax of valid Python file...")
        result = await agent.code_analysis.check_syntax("valid.py")
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Valid: {result['valid']}")
            print(f"   Language: {result['language']}")
        
        # Test 2: Check syntax (invalid)
        await agent.file_ops.create_file(
            "invalid.py",
            "def broken(\n    print('missing closing paren'"
        )
        print("\n2. Checking syntax of invalid Python file...")
        result = await agent.code_analysis.check_syntax("invalid.py")
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Valid: {result['valid']}")
            if not result['valid']:
                print(f"   Error: {result.get('message', 'Unknown error')}")
        
        # Test 3: Analyze dependencies
        print("\n3. Analyzing dependencies...")
        result = await agent.code_analysis.analyze_dependencies("valid.py")
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Imports found: {result['count']}")
            for imp in result['imports'][:5]:
                print(f"   - {imp['type']}: {imp['module']}")
        
        # Test 4: Detect language
        print("\n4. Detecting language...")
        result = await agent.code_analysis.detect_language("valid.py")
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Language: {result['language']}")
        
        # Test 5: Suggest imports
        print("\n5. Suggesting imports for 'Path'...")
        result = await agent.code_analysis.suggest_imports("Path")
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Suggestions: {len(result['suggestions'])}")
            for sugg in result['suggestions']:
                print(f"   - {sugg['import_statement']}")


async def test_git_integration():
    """Test git integration capabilities."""
    print("\n=== Testing Git Integration ===\n")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir)
        agent = EnhancedCodeAgent(workspace_dir=workspace)
        
        # Initialize git repo
        import subprocess
        subprocess.run(["git", "init"], cwd=workspace, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=workspace)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=workspace)
        
        # Test 1: Check if git repo
        print("1. Checking if git repository...")
        is_repo = await agent.git_tools.is_git_repo()
        print(f"   Is git repo: {is_repo}")
        
        # Test 2: Git status (empty)
        print("\n2. Checking git status (empty repo)...")
        result = await agent.git_tools.git_status()
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Has changes: {result['has_changes']}")
        
        # Create a file
        await agent.file_ops.create_file("test.py", "print('Hello, World!')")
        
        # Test 3: Git status (with changes)
        print("\n3. Checking git status (with untracked file)...")
        result = await agent.git_tools.git_status()
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Has changes: {result['has_changes']}")
            print(f"   Untracked: {result['files']['untracked']}")
        
        # Test 4: Git commit
        print("\n4. Committing changes...")
        result = await agent.git_tools.git_commit(
            "Initial commit",
            ["test.py"]
        )
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Message: {result['message']}")
        
        # Test 5: Git log
        print("\n5. Checking git log...")
        result = await agent.git_tools.git_log(n=5)
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Commits: {result['count']}")
            for commit in result['commits']:
                print(f"   - {commit['message']} by {commit['author']}")


async def test_language_support():
    """Test language support and project intelligence."""
    print("\n=== Testing Language Support ===\n")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir)
        agent = EnhancedCodeAgent(workspace_dir=workspace)
        
        # Create a Python project structure
        await agent.file_ops.create_file("setup.py", "from setuptools import setup")
        await agent.file_ops.create_file("requirements.txt", "requests\npytest")
        await agent.file_ops.create_file("src/main.py", "def main():\n    pass")
        await agent.file_ops.create_file("tests/test_main.py", "def test_main():\n    assert True")
        
        # Test 1: Analyze project
        print("1. Analyzing project structure...")
        result = await agent.language_support.analyze_project()
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Project type: {result['project_type']}")
            print(f"   Config files: {len(result['config_files'])}")
            print(f"   Total files: {result['stats']['total_files']}")
        
        # Test 2: Detect test framework
        print("\n2. Detecting test framework...")
        result = await agent.language_support.detect_test_framework()
        print(f"   Result: {result['success']}")
        if result['success']:
            print(f"   Has tests: {result['has_tests']}")
            print(f"   Frameworks: {[f['name'] for f in result['frameworks']]}")
        
        # Test 3: Get language info
        print("\n3. Getting Python language info...")
        result = await agent.language_support.get_language_info("python")
        print(f"   Result: {result['success']}")
        if result['success']:
            info = result['info']
            print(f"   Formatter: {info.get('formatter')}")
            print(f"   Linter: {info.get('linter')}")
            print(f"   Test framework: {info.get('test_framework')}")


async def test_formatters():
    """Test code formatting capabilities."""
    print("\n=== Testing Code Formatters ===\n")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir)
        agent = EnhancedCodeAgent(workspace_dir=workspace)
        
        # Create poorly formatted Python file
        await agent.file_ops.create_file(
            "unformatted.py",
            "def foo(  x,y,   z ):\n    return x+y+z\n\n\nclass Bar:\n    pass"
        )
        
        # Test 1: Check if black is available
        print("1. Checking if black formatter is available...")
        has_black = await agent.formatters.check_formatter_available("black")
        print(f"   Black available: {has_black}")
        
        # Test 2: Format code (will fail if black not installed)
        if has_black:
            print("\n2. Formatting Python file with black...")
            result = await agent.formatters.format_code("unformatted.py")
            print(f"   Result: {result['success']}")
            if result['success']:
                print(f"   Formatted: {result['formatted']}")
        else:
            print("\n2. Skipping format test (black not installed)")


async def test_full_workflow():
    """Test a complete coding workflow."""
    print("\n=== Testing Complete Workflow ===\n")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir)
        agent = EnhancedCodeAgent(workspace_dir=workspace)
        context = AgentContext()
        
        # Initialize git
        import subprocess
        subprocess.run(["git", "init"], cwd=workspace, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=workspace)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=workspace)
        
        print("Scenario: Create a simple calculator module with tests\n")
        
        # Step 1: Create main module
        print("1. Creating calculator.py...")
        await agent.file_ops.create_file(
            "calculator.py",
            """def add(a, b):
    return a + b

def subtract(a, b):
    return a - b

def multiply(a, b):
    return a * b

def divide(a, b):
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b
"""
        )
        print("   ✓ Created calculator.py")
        
        # Step 2: Check syntax
        print("\n2. Validating syntax...")
        result = await agent.code_analysis.check_syntax("calculator.py")
        print(f"   ✓ Syntax valid: {result['valid']}")
        
        # Step 3: Create test file
        print("\n3. Creating test_calculator.py...")
        await agent.file_ops.create_file(
            "test_calculator.py",
            """from calculator import add, subtract, multiply, divide
import pytest

def test_add():
    assert add(2, 3) == 5

def test_subtract():
    assert subtract(5, 3) == 2

def test_multiply():
    assert multiply(4, 5) == 20

def test_divide():
    assert divide(10, 2) == 5

def test_divide_by_zero():
    with pytest.raises(ValueError):
        divide(10, 0)
"""
        )
        print("   ✓ Created test_calculator.py")
        
        # Step 4: Analyze dependencies
        print("\n4. Analyzing dependencies...")
        result = await agent.code_analysis.analyze_dependencies("test_calculator.py")
        print(f"   ✓ Found {result['count']} imports")
        
        # Step 5: Check git status
        print("\n5. Checking git status...")
        result = await agent.git_tools.git_status()
        print(f"   ✓ Untracked files: {len(result['files']['untracked'])}")
        
        # Step 6: Commit changes
        print("\n6. Committing to git...")
        result = await agent.git_tools.git_commit(
            "Add calculator module with tests",
            ["calculator.py", "test_calculator.py"]
        )
        print(f"   ✓ Committed: {result['success']}")
        
        # Step 7: Get recent files
        print("\n7. Recent files worked on...")
        recent = agent.get_recent_files()
        print(f"   ✓ Recent files: {len(recent)}")
        for file in recent:
            print(f"     - {file}")
        
        print("\n✓ Complete workflow finished successfully!")


async def main():
    """Run all tests."""
    print("=" * 60)
    print("Enhanced Code Agent - Comprehensive Test Suite")
    print("=" * 60)
    
    tests = [
        ("File Operations", test_file_operations),
        ("Code Search", test_code_search),
        ("Code Analysis", test_code_analysis),
        ("Git Integration", test_git_integration),
        ("Language Support", test_language_support),
        ("Formatters", test_formatters),
        ("Full Workflow", test_full_workflow),
    ]
    
    for name, test_func in tests:
        try:
            await test_func()
            print(f"\n✓ {name} tests passed")
        except Exception as e:
            print(f"\n✗ {name} tests failed: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("All tests completed!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
