"""Intelligent model selection based on task requirements and constraints."""

from typing import List, Optional, Dict, Any
from enum import Enum


class TaskType(Enum):
    """Types of tasks for model selection."""
    CODE_GENERATION = "code_generation"
    CODE_REVIEW = "code_review"
    CHAT = "chat"
    SIMPLE_TASKS = "simple_tasks"
    REASONING = "reasoning"
    DATA_ANALYSIS = "data_analysis"


class ComplexityLevel(Enum):
    """Complexity levels for tasks."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ModelSelector:
    """Select optimal model based on task requirements and constraints."""

    # Model capabilities and quality scores (0-1)
    MODEL_RATINGS = {
        # Anthropic Claude models
        "anthropic/claude-opus-4": {
            "code": 0.98,
            "reasoning": 0.99,
            "chat": 0.97,
            "speed": 0.70,
            "cost_efficiency": 0.20,
        },
        "anthropic/claude-3.5-sonnet": {
            "code": 0.95,
            "reasoning": 0.95,
            "chat": 0.95,
            "speed": 0.85,
            "cost_efficiency": 0.75,
        },
        "anthropic/claude-3-5-haiku": {
            "code": 0.80,
            "reasoning": 0.80,
            "chat": 0.85,
            "speed": 0.95,
            "cost_efficiency": 0.95,
        },
        # OpenAI models
        "openai/gpt-4-turbo": {
            "code": 0.92,
            "reasoning": 0.94,
            "chat": 0.93,
            "speed": 0.80,
            "cost_efficiency": 0.65,
        },
        "openai/gpt-4": {
            "code": 0.90,
            "reasoning": 0.93,
            "chat": 0.92,
            "speed": 0.70,
            "cost_efficiency": 0.50,
        },
        "openai/gpt-3.5-turbo": {
            "code": 0.75,
            "reasoning": 0.75,
            "chat": 0.80,
            "speed": 0.95,
            "cost_efficiency": 0.98,
        },
        # Nvidia models
        "nvidia/llama-3.1-nemotron-70b": {
            "code": 0.88,
            "reasoning": 0.87,
            "chat": 0.85,
            "speed": 0.85,
            "cost_efficiency": 0.88,
        },
        # Qwen models
        "qwen/qwen-2.5-coder-32b": {
            "code": 0.92,
            "reasoning": 0.82,
            "chat": 0.75,
            "speed": 0.90,
            "cost_efficiency": 0.95,
        },
        "qwen/qwen-2.5-72b-instruct": {
            "code": 0.85,
            "reasoning": 0.85,
            "chat": 0.83,
            "speed": 0.85,
            "cost_efficiency": 0.90,
        },
        "qwen/qwen-2.5-7b-instruct": {
            "code": 0.65,
            "reasoning": 0.65,
            "chat": 0.70,
            "speed": 0.98,
            "cost_efficiency": 0.99,
        },
    }

    # Task type to capability mapping
    TASK_CAPABILITIES = {
        TaskType.CODE_GENERATION: "code",
        TaskType.CODE_REVIEW: "code",
        TaskType.CHAT: "chat",
        TaskType.SIMPLE_TASKS: "chat",
        TaskType.REASONING: "reasoning",
        TaskType.DATA_ANALYSIS: "reasoning",
    }

    def __init__(self, available_models: Optional[List[Any]] = None):
        """Initialize model selector.

        Args:
            available_models: List of available ModelInfo objects from OpenRouter
        """
        self.available_models = available_models or []

    def select_model(
        self,
        task_type: TaskType,
        complexity: ComplexityLevel,
        max_cost: Optional[float] = None,
        max_latency: Optional[float] = None,
        prefer_speed: bool = False,
    ) -> str:
        """Select best model for task.

        Args:
            task_type: Type of task (code_generation, chat, etc.)
            complexity: Complexity level (low, medium, high)
            max_cost: Maximum cost per request in USD
            max_latency: Maximum acceptable latency in seconds
            prefer_speed: Prefer faster models over quality

        Returns:
            model_id (e.g., "anthropic/claude-3.5-sonnet")
        """
        # Get capability key for this task type
        capability = self.TASK_CAPABILITIES.get(task_type, "chat")

        # Filter models based on constraints
        candidates = []

        for model_id, ratings in self.MODEL_RATINGS.items():
            # Check if model is available
            if self.available_models:
                if not any(m.id == model_id for m in self.available_models):
                    continue

            # Check cost constraint
            if max_cost is not None:
                model_info = self._get_model_info(model_id)
                if model_info:
                    estimated_cost = self._estimate_request_cost(model_info)
                    if estimated_cost > max_cost:
                        continue

            # Calculate score based on requirements
            quality_score = ratings.get(capability, 0.5)
            speed_score = ratings.get("speed", 0.5)
            cost_score = ratings.get("cost_efficiency", 0.5)

            # Adjust weights based on complexity
            if complexity == ComplexityLevel.HIGH:
                # High complexity: prioritize quality
                score = quality_score * 0.7 + speed_score * 0.1 + cost_score * 0.2
            elif complexity == ComplexityLevel.MEDIUM:
                # Medium: balanced
                score = quality_score * 0.5 + speed_score * 0.25 + cost_score * 0.25
            else:
                # Low complexity: prioritize cost/speed
                score = quality_score * 0.3 + speed_score * 0.3 + cost_score * 0.4

            # Adjust if speed preferred
            if prefer_speed:
                score = quality_score * 0.4 + speed_score * 0.5 + cost_score * 0.1

            # Adjust if latency constraint
            if max_latency is not None and max_latency < 5.0:
                # Need fast model
                score = quality_score * 0.3 + speed_score * 0.6 + cost_score * 0.1

            candidates.append((model_id, score))

        # Sort by score descending
        candidates.sort(key=lambda x: x[1], reverse=True)

        # Return best model or fallback
        if candidates:
            return candidates[0][0]

        # Fallback to default
        return "anthropic/claude-3.5-sonnet"

    def recommend_cheaper_model(
        self,
        current_model: str,
        task_type: TaskType,
        quality_threshold: float = 0.9,
    ) -> Optional[Dict[str, Any]]:
        """Find cheaper model with similar quality.

        Args:
            current_model: Currently used model ID
            task_type: Type of task
            quality_threshold: Minimum quality ratio (0-1) compared to current

        Returns:
            Dictionary with recommendation or None if current is optimal
        """
        current_ratings = self.MODEL_RATINGS.get(current_model)
        if not current_ratings:
            return None

        capability = self.TASK_CAPABILITIES.get(task_type, "chat")
        current_quality = current_ratings.get(capability, 0)
        current_cost = current_ratings.get("cost_efficiency", 0)

        # Find cheaper alternatives
        alternatives = []

        for model_id, ratings in self.MODEL_RATINGS.items():
            if model_id == current_model:
                continue

            quality = ratings.get(capability, 0)
            cost = ratings.get("cost_efficiency", 0)

            # Check quality threshold
            quality_ratio = quality / current_quality if current_quality > 0 else 0

            if quality_ratio >= quality_threshold and cost > current_cost:
                # This model is cheaper and meets quality threshold
                savings_ratio = (cost - current_cost) / current_cost if current_cost > 0 else 0

                alternatives.append({
                    "model_id": model_id,
                    "quality_ratio": quality_ratio,
                    "savings_ratio": savings_ratio,
                    "quality_score": quality,
                    "cost_score": cost,
                })

        # Sort by savings
        alternatives.sort(key=lambda x: x["savings_ratio"], reverse=True)

        if alternatives:
            best = alternatives[0]
            return {
                "current_model": current_model,
                "suggested_model": best["model_id"],
                "quality_ratio": best["quality_ratio"],
                "estimated_savings": f"{best['savings_ratio'] * 100:.0f}%",
            }

        return None

    def get_model_recommendations(
        self,
        task_type: TaskType,
        top_n: int = 3,
    ) -> List[Dict[str, Any]]:
        """Get top N model recommendations for a task type.

        Args:
            task_type: Type of task
            top_n: Number of recommendations to return

        Returns:
            List of dictionaries with model info and scores
        """
        capability = self.TASK_CAPABILITIES.get(task_type, "chat")

        recommendations = []

        for model_id, ratings in self.MODEL_RATINGS.items():
            quality = ratings.get(capability, 0)
            speed = ratings.get("speed", 0)
            cost = ratings.get("cost_efficiency", 0)

            recommendations.append({
                "model_id": model_id,
                "quality": quality,
                "speed": speed,
                "cost_efficiency": cost,
                "overall_score": (quality * 0.5 + speed * 0.25 + cost * 0.25),
            })

        # Sort by overall score
        recommendations.sort(key=lambda x: x["overall_score"], reverse=True)

        return recommendations[:top_n]

    def _get_model_info(self, model_id: str) -> Optional[Any]:
        """Get model info from available models."""
        for model in self.available_models:
            if model.id == model_id:
                return model
        return None

    def _estimate_request_cost(self, model_info: Any) -> float:
        """Estimate cost per request.

        Assumes typical request: 1000 input tokens, 500 output tokens
        """
        input_tokens = 1000
        output_tokens = 500

        input_cost = input_tokens * model_info.price_input
        output_cost = output_tokens * model_info.price_output

        return input_cost + output_cost


class AutoSelector:
    """Automatic model selection based on context."""

    def __init__(self, selector: ModelSelector):
        """Initialize auto selector.

        Args:
            selector: ModelSelector instance
        """
        self.selector = selector

    def select_for_prompt(
        self,
        prompt: str,
        history_length: int = 0,
        max_cost: Optional[float] = None,
    ) -> str:
        """Automatically select model based on prompt analysis.

        Args:
            prompt: User prompt
            history_length: Length of conversation history
            max_cost: Maximum cost constraint

        Returns:
            Selected model ID
        """
        # Analyze prompt to determine task type and complexity
        task_type, complexity = self._analyze_prompt(prompt, history_length)

        return self.selector.select_model(
            task_type=task_type,
            complexity=complexity,
            max_cost=max_cost,
        )

    def _analyze_prompt(
        self,
        prompt: str,
        history_length: int,
    ) -> tuple[TaskType, ComplexityLevel]:
        """Analyze prompt to determine task type and complexity.

        Args:
            prompt: User prompt
            history_length: Conversation history length

        Returns:
            Tuple of (TaskType, ComplexityLevel)
        """
        prompt_lower = prompt.lower()

        # Determine task type
        if any(kw in prompt_lower for kw in ["code", "implement", "function", "class", "debug", "fix", "write code"]):
            task_type = TaskType.CODE_GENERATION
        elif any(kw in prompt_lower for kw in ["review", "analyze", "check", "optimize", "refactor"]):
            task_type = TaskType.CODE_REVIEW
        elif any(kw in prompt_lower for kw in ["explain", "reason", "why", "how does", "compare"]):
            task_type = TaskType.REASONING
        elif any(kw in prompt_lower for kw in ["analyze data", "statistics", "calculate", "metrics"]):
            task_type = TaskType.DATA_ANALYSIS
        else:
            task_type = TaskType.CHAT

        # Determine complexity
        prompt_length = len(prompt)
        word_count = len(prompt.split())

        # Check for complexity indicators
        complex_keywords = ["complex", "advanced", "detailed", "comprehensive", "thorough", "deep"]
        simple_keywords = ["simple", "quick", "basic", "brief", "short"]

        has_complex = any(kw in prompt_lower for kw in complex_keywords)
        has_simple = any(kw in prompt_lower for kw in simple_keywords)

        if has_complex or prompt_length > 500 or word_count > 100 or history_length > 10:
            complexity = ComplexityLevel.HIGH
        elif has_simple or prompt_length < 100 or word_count < 20:
            complexity = ComplexityLevel.LOW
        else:
            complexity = ComplexityLevel.MEDIUM

        return task_type, complexity
