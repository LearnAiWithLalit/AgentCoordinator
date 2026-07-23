"""Performance tests for critical operations."""

import pytest
import time
from typing import List


@pytest.mark.slow
class TestTokenCountingPerformance:
    """Test token counting performance."""

    def test_small_text_performance(self):
        """Test token counting on small text."""
        from src.utils.token_counter import TokenCounter

        counter = TokenCounter()
        text = "Hello, how are you today?"

        start = time.time()
        for _ in range(100):
            tokens = counter.count_tokens(text, "gpt-4")
        elapsed = time.time() - start

        # Should be fast
        assert elapsed < 1.0
        assert tokens > 0

    def test_large_text_performance(self):
        """Test token counting on large text."""
        from src.utils.token_counter import TokenCounter

        counter = TokenCounter()
        # Generate large text (10KB)
        text = "word " * 2000

        start = time.time()
        tokens = counter.count_tokens(text, "gpt-4")
        elapsed = time.time() - start

        # Should still be reasonably fast
        assert elapsed < 2.0
        assert tokens > 1000


@pytest.mark.slow
class TestSearchPerformance:
    """Test code search performance."""

    @pytest.mark.asyncio
    async def test_search_small_codebase(self, sample_project):
        """Test search on small codebase."""
        from src.agents.code_agent import CodeAgent

        config = {"workspace": str(sample_project)}
        agent = CodeAgent(config)

        start = time.time()
        results = await agent.search_code("def main")
        elapsed = time.time() - start

        # Should be fast for small codebase
        assert elapsed < 1.0
        assert len(results) > 0

    @pytest.mark.asyncio
    async def test_list_files_performance(self, sample_project):
        """Test listing files performance."""
        from src.agents.code_agent import CodeAgent

        config = {"workspace": str(sample_project)}
        agent = CodeAgent(config)

        start = time.time()
        files = await agent.list_files()
        elapsed = time.time() - start

        # Should be fast
        assert elapsed < 0.5
        assert len(files) > 0


@pytest.mark.slow
class TestDatabasePerformance:
    """Test database operation performance."""

    @pytest.mark.asyncio
    async def test_bulk_insert_performance(self, temp_db):
        """Test bulk insert performance."""
        from src.storage.database import Database
        from datetime import datetime

        db = Database(temp_db)
        await db.initialize()

        conversations = [
            {
                "id": f"conv_{i}",
                "title": f"Conversation {i}",
                "created_at": datetime.utcnow().isoformat(),
                "messages": [],
            }
            for i in range(100)
        ]

        start = time.time()
        for conv in conversations:
            await db.save_conversation(conv)
        elapsed = time.time() - start

        # Should handle 100 inserts reasonably fast
        assert elapsed < 5.0

    @pytest.mark.asyncio
    async def test_query_performance(self, temp_db):
        """Test query performance."""
        from src.storage.database import Database
        from datetime import datetime

        db = Database(temp_db)
        await db.initialize()

        # Insert test data
        for i in range(50):
            conv = {
                "id": f"conv_{i}",
                "title": f"Test {i}",
                "created_at": datetime.utcnow().isoformat(),
                "messages": [],
            }
            await db.save_conversation(conv)

        # Test query performance
        start = time.time()
        results = await db.search_conversations("Test")
        elapsed = time.time() - start

        # Should be fast
        assert elapsed < 1.0
        assert len(results) > 0
