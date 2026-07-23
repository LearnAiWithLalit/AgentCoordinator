"""Intent classification for agent routing."""

import re
from enum import Enum
from typing import Any, Optional


class IntentType(Enum):
    """Types of user intents."""

    CODE = "code"  # Coding tasks, file operations
    CHAT = "chat"  # General conversation
    BROWSE = "browse"  # Web browsing, screenshots
    MEMORY = "memory"  # Memory management, recall
    SEARCH = "search"  # Code/file search


class Intent:
    """Classified user intent."""

    def __init__(
        self,
        intent_type: IntentType,
        confidence: float,
        reasoning: str = "",
        metadata: Optional[dict[str, Any]] = None,
    ):
        """Initialize intent.

        Args:
            intent_type: Type of intent
            confidence: Confidence score (0-1)
            reasoning: Explanation for classification
            metadata: Additional metadata
        """
        self.intent_type = intent_type
        self.confidence = confidence
        self.reasoning = reasoning
        self.metadata = metadata or {}


class IntentClassifier:
    """Classifies user intent for agent routing."""

    # Keyword patterns for each intent type
    CODE_KEYWORDS = [
        r"\bcode\b",
        r"\bfile\b",
        r"\bfunction\b",
        r"\bclass\b",
        r"\bimport\b",
        r"\bbug\b",
        r"\bfix\b",
        r"\bwrite\b",
        r"\bcreate\b",
        r"\bimplement\b",
        r"\brefactor\b",
        r"\btest\b",
        r"\bdebug\b",
        r"\berror\b",
        r"\.py\b",
        r"\.js\b",
        r"\.ts\b",
        r"\.java\b",
    ]

    BROWSE_KEYWORDS = [
        r"\bbrowse\b",
        r"\bwebsite\b",
        r"\bpage\b",
        r"\burl\b",
        r"\bscreenshot\b",
        r"\bclick\b",
        r"\bnavigate\b",
        r"\bopen.*browser\b",
        r"\bweb\b",
    ]

    MEMORY_KEYWORDS = [
        r"\bremember\b",
        r"\brecall\b",
        r"\bmemory\b",
        r"\bwhat did i\b",
        r"\bwhat was\b",
        r"\bearlier\b",
        r"\bprevious\b",
        r"\bhistory\b",
        r"\bforget\b",
    ]

    SEARCH_KEYWORDS = [
        r"\bfind\b",
        r"\bsearch\b",
        r"\blocate\b",
        r"\bwhere is\b",
        r"\bshow me\b",
        r"\blist\b",
        r"\bgrep\b",
    ]

    # Explicit commands
    EXPLICIT_COMMANDS = {
        "/code": IntentType.CODE,
        "/chat": IntentType.CHAT,
        "/browse": IntentType.BROWSE,
        "/browser": IntentType.BROWSE,
        "/memory": IntentType.MEMORY,
        "/search": IntentType.SEARCH,
    }

    def __init__(self, use_llm: bool = False, provider: Optional[Any] = None):
        """Initialize classifier.

        Args:
            use_llm: Whether to use LLM for classification
            provider: LLM provider for advanced classification
        """
        self.use_llm = use_llm
        self.provider = provider
        self._cache: dict[str, Intent] = {}

    async def classify(self, message: str) -> Intent:
        """Classify user message intent.

        Args:
            message: User message

        Returns:
            Classified intent
        """
        # Check cache
        cache_key = message.lower().strip()
        if cache_key in self._cache:
            return self._cache[cache_key]

        # Check for explicit commands
        intent = self._check_explicit_command(message)
        if intent:
            self._cache[cache_key] = intent
            return intent

        # Use keyword-based classification
        intent = self._keyword_classify(message)

        # Fallback to LLM if available and confidence is low
        if self.use_llm and self.provider and intent.confidence < 0.7:
            intent = await self._llm_classify(message)

        self._cache[cache_key] = intent
        return intent

    def _check_explicit_command(self, message: str) -> Optional[Intent]:
        """Check for explicit agent commands.

        Args:
            message: User message

        Returns:
            Intent if explicit command found, None otherwise
        """
        message_lower = message.lower().strip()

        for command, intent_type in self.EXPLICIT_COMMANDS.items():
            if message_lower.startswith(command):
                return Intent(
                    intent_type=intent_type,
                    confidence=1.0,
                    reasoning=f"Explicit command: {command}",
                )

        return None

    def _keyword_classify(self, message: str) -> Intent:
        """Classify using keyword matching.

        Args:
            message: User message

        Returns:
            Classified intent
        """
        message_lower = message.lower()

        # Score each intent type
        scores = {
            IntentType.CODE: self._score_keywords(message_lower, self.CODE_KEYWORDS),
            IntentType.BROWSE: self._score_keywords(
                message_lower, self.BROWSE_KEYWORDS
            ),
            IntentType.MEMORY: self._score_keywords(
                message_lower, self.MEMORY_KEYWORDS
            ),
            IntentType.SEARCH: self._score_keywords(
                message_lower, self.SEARCH_KEYWORDS
            ),
        }

        # Default to chat if no strong signal
        scores[IntentType.CHAT] = 0.3

        # Get best match
        best_intent = max(scores.items(), key=lambda x: x[1])
        intent_type, confidence = best_intent

        return Intent(
            intent_type=intent_type,
            confidence=min(confidence, 1.0),
            reasoning=f"Keyword-based classification (score: {confidence:.2f})",
        )

    def _score_keywords(self, message: str, keywords: list[str]) -> float:
        """Score message against keyword patterns.

        Args:
            message: Message to score
            keywords: List of regex patterns

        Returns:
            Confidence score
        """
        matches = 0
        for pattern in keywords:
            if re.search(pattern, message, re.IGNORECASE):
                matches += 1

        # Normalize score
        if not keywords:
            return 0.0

        return min(matches / len(keywords) * 2, 1.0)

    async def _llm_classify(self, message: str) -> Intent:
        """Classify using LLM.

        Args:
            message: User message

        Returns:
            Classified intent
        """
        if not self.provider:
            return Intent(
                intent_type=IntentType.CHAT,
                confidence=0.5,
                reasoning="LLM classification unavailable",
            )

        prompt = f"""Classify the following user message into one of these intent categories:
- CODE: Coding tasks, file operations, debugging, implementation
- CHAT: General conversation, questions, discussion
- BROWSE: Web browsing, screenshots, navigation
- MEMORY: Remembering or recalling previous conversations
- SEARCH: Searching for files or code

Message: "{message}"

Respond with just the category name and confidence (0-1):
Category: <CATEGORY>
Confidence: <SCORE>
Reasoning: <SHORT_EXPLANATION>"""

        try:
            messages = [{"role": "user", "content": prompt}]
            response = await self.provider.chat(messages, temperature=0.1)

            # Parse response
            content = response.content.strip()
            category = re.search(r"Category:\s*(\w+)", content, re.IGNORECASE)
            confidence = re.search(r"Confidence:\s*([\d.]+)", content, re.IGNORECASE)
            reasoning = re.search(r"Reasoning:\s*(.+)", content, re.IGNORECASE)

            if category:
                intent_type = IntentType(category.group(1).lower())
                conf_score = float(confidence.group(1)) if confidence else 0.7
                reason = reasoning.group(1) if reasoning else "LLM classification"

                return Intent(
                    intent_type=intent_type,
                    confidence=conf_score,
                    reasoning=reason,
                )

        except Exception as e:
            print(f"Warning: LLM classification failed: {e}")

        # Fallback
        return Intent(
            intent_type=IntentType.CHAT,
            confidence=0.5,
            reasoning="LLM classification failed, defaulting to CHAT",
        )

    def clear_cache(self) -> None:
        """Clear classification cache."""
        self._cache.clear()
