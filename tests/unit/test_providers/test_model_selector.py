"""Unit tests for model selector."""

import pytest
from src.providers.model_selector import (
    ModelSelector,
    TaskType,
    ComplexityLevel,
    AutoSelector,
)
from src.providers.openrouter import ModelInfo


@pytest.fixture
def sample_models():
    """Create sample models for testing."""
    models_data = [
        {
            "id": "anthropic/claude-opus-4",
            "name": "Claude Opus 4",
            "context_length": 200000,
            "pricing": {"prompt": "0.000015", "completion": "0.000075"},
        },
        {
            "id": "anthropic/claude-3.5-sonnet",
            "name": "Claude 3.5 Sonnet",
            "context_length": 200000,
            "pricing": {"prompt": "0.000003", "completion": "0.000015"},
        },
        {
            "id": "qwen/qwen-2.5-7b-instruct",
            "name": "Qwen 2.5 7B",
            "context_length": 32000,
            "pricing": {"prompt": "0.0000008", "completion": "0.0000008"},
        },
    ]
    return [ModelInfo(data) for data in models_data]


class TestModelSelector:
    """Tests for ModelSelector class."""

    def test_initialization(self, sample_models):
        """Test selector initialization."""
        selector = ModelSelector(sample_models)
        assert len(selector.available_models) == 3

    def test_select_model_high_complexity(self, sample_models):
        """Test model selection for high complexity tasks."""
        selector = ModelSelector(sample_models)

        model = selector.select_model(
            task_type=TaskType.CODE_GENERATION,
            complexity=ComplexityLevel.HIGH,
        )

        # Should select high-quality model
        assert "opus" in model.lower() or "sonnet" in model.lower()

    def test_select_model_low_complexity(self, sample_models):
        """Test model selection for low complexity tasks."""
        selector = ModelSelector(sample_models)

        model = selector.select_model(
            task_type=TaskType.SIMPLE_TASKS,
            complexity=ComplexityLevel.LOW,
        )

        # Should select cheaper model
        assert "qwen" in model.lower() or "haiku" in model.lower()

    def test_select_model_with_cost_constraint(self, sample_models):
        """Test model selection with cost constraint."""
        selector = ModelSelector(sample_models)

        model = selector.select_model(
            task_type=TaskType.CODE_GENERATION,
            complexity=ComplexityLevel.MEDIUM,
            max_cost=0.00001,  # Very low cost limit
        )

        # Should select cheapest model
        assert "qwen" in model.lower()

    def test_select_model_prefer_speed(self, sample_models):
        """Test model selection preferring speed."""
        selector = ModelSelector(sample_models)

        model = selector.select_model(
            task_type=TaskType.CHAT,
            complexity=ComplexityLevel.MEDIUM,
            prefer_speed=True,
        )

        # Should prioritize faster models
        assert model in selector.MODEL_RATINGS

    def test_recommend_cheaper_model(self, sample_models):
        """Test recommendation of cheaper alternatives."""
        selector = ModelSelector(sample_models)

        recommendation = selector.recommend_cheaper_model(
            current_model="anthropic/claude-opus-4",
            task_type=TaskType.CODE_GENERATION,
            quality_threshold=0.9,
        )

        assert recommendation is not None
        assert recommendation["suggested_model"] != "anthropic/claude-opus-4"
        assert "savings" in recommendation["estimated_savings"]

    def test_recommend_cheaper_model_already_optimal(self, sample_models):
        """Test recommendation when already using cheapest model."""
        selector = ModelSelector(sample_models)

        recommendation = selector.recommend_cheaper_model(
            current_model="qwen/qwen-2.5-7b-instruct",
            task_type=TaskType.SIMPLE_TASKS,
            quality_threshold=0.9,
        )

        # Should return None - already using cheapest
        assert recommendation is None

    def test_get_model_recommendations(self, sample_models):
        """Test getting top N recommendations."""
        selector = ModelSelector(sample_models)

        recommendations = selector.get_model_recommendations(
            task_type=TaskType.CODE_GENERATION,
            top_n=3,
        )

        assert len(recommendations) == 3
        assert all("model_id" in rec for rec in recommendations)
        assert all("quality" in rec for rec in recommendations)

    def test_task_capabilities_mapping(self):
        """Test task type to capability mapping."""
        selector = ModelSelector()

        assert selector.TASK_CAPABILITIES[TaskType.CODE_GENERATION] == "code"
        assert selector.TASK_CAPABILITIES[TaskType.CHAT] == "chat"
        assert selector.TASK_CAPABILITIES[TaskType.REASONING] == "reasoning"


class TestAutoSelector:
    """Tests for AutoSelector class."""

    def test_initialization(self, sample_models):
        """Test auto selector initialization."""
        selector = ModelSelector(sample_models)
        auto_selector = AutoSelector(selector)

        assert auto_selector.selector == selector

    def test_select_for_prompt_code_generation(self, sample_models):
        """Test auto selection for code generation prompt."""
        selector = ModelSelector(sample_models)
        auto_selector = AutoSelector(selector)

        model = auto_selector.select_for_prompt(
            prompt="Write a function to implement binary search in Python",
            history_length=0,
        )

        assert model in selector.MODEL_RATINGS

    def test_select_for_prompt_simple_chat(self, sample_models):
        """Test auto selection for simple chat."""
        selector = ModelSelector(sample_models)
        auto_selector = AutoSelector(selector)

        model = auto_selector.select_for_prompt(
            prompt="Hi",
            history_length=0,
        )

        # Should select cheaper model for simple prompt
        assert model in selector.MODEL_RATINGS

    def test_select_for_prompt_complex_task(self, sample_models):
        """Test auto selection for complex task."""
        selector = ModelSelector(sample_models)
        auto_selector = AutoSelector(selector)

        long_prompt = "Implement a comprehensive distributed system with " * 20

        model = auto_selector.select_for_prompt(
            prompt=long_prompt,
            history_length=5,
        )

        # Should select high-quality model for complex task
        assert model in selector.MODEL_RATINGS

    def test_analyze_prompt_code_keywords(self, sample_models):
        """Test prompt analysis detects code keywords."""
        selector = ModelSelector(sample_models)
        auto_selector = AutoSelector(selector)

        task_type, complexity = auto_selector._analyze_prompt(
            "Write code to implement a function",
            history_length=0,
        )

        assert task_type == TaskType.CODE_GENERATION

    def test_analyze_prompt_complexity_indicators(self, sample_models):
        """Test prompt analysis detects complexity."""
        selector = ModelSelector(sample_models)
        auto_selector = AutoSelector(selector)

        # High complexity
        task_type, complexity = auto_selector._analyze_prompt(
            "Implement a complex distributed system with detailed architecture",
            history_length=0,
        )
        assert complexity == ComplexityLevel.HIGH

        # Low complexity
        task_type, complexity = auto_selector._analyze_prompt(
            "Simple quick task",
            history_length=0,
        )
        assert complexity == ComplexityLevel.LOW


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
