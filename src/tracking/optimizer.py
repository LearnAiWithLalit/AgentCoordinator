"""Cost optimization engine for intelligent provider selection."""

from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass

from .pricing import PricingDatabase, get_pricing


@dataclass
class OptimizationSuggestion:
    """A cost optimization suggestion."""

    type: str  # "provider_switch", "model_downgrade", "use_local", etc.
    title: str
    description: str
    potential_savings: float  # USD
    potential_savings_percent: float
    priority: int  # 1=high, 2=medium, 3=low


class CostOptimizer:
    """Engine for cost optimization and suggestions."""

    def __init__(self, pricing: Optional[PricingDatabase] = None):
        """Initialize optimizer.

        Args:
            pricing: Optional pricing database
        """
        self.pricing = pricing or get_pricing()

    def suggest_cheapest_provider(
        self,
        input_tokens: int,
        output_tokens: int,
        exclude_local: bool = False,
    ) -> Tuple[str, str, float]:
        """Suggest the cheapest provider and model for a request.

        Args:
            input_tokens: Estimated input tokens
            output_tokens: Estimated output tokens
            exclude_local: Whether to exclude local providers

        Returns:
            Tuple of (provider, model, cost)
        """
        costs = self.pricing.compare_costs(input_tokens, output_tokens)

        cheapest_provider = None
        cheapest_model = None
        cheapest_cost = float("inf")

        for provider, models in costs.items():
            # Skip local if requested
            if exclude_local and provider == "ollama":
                continue

            for model, cost in models.items():
                if cost < cheapest_cost:
                    cheapest_cost = cost
                    cheapest_provider = provider
                    cheapest_model = model

        return (
            cheapest_provider or "anthropic",
            cheapest_model or "claude-haiku-4",
            cheapest_cost,
        )

    def analyze_usage_patterns(
        self,
        provider_stats: Dict[str, Any],
    ) -> List[OptimizationSuggestion]:
        """Analyze usage patterns and generate suggestions.

        Args:
            provider_stats: Provider statistics from tracker

        Returns:
            List of optimization suggestions
        """
        suggestions = []

        # Check if using expensive providers
        total_cost = sum(s["total_cost"] for s in provider_stats.values())

        for provider, stats in provider_stats.items():
            if provider == "ollama":
                continue

            provider_cost = stats["total_cost"]
            provider_tokens = stats["total_tokens"]

            # Estimate what same tokens would cost with Ollama (free)
            if provider_cost > 1.0:  # Significant cost
                savings = provider_cost
                savings_percent = 100.0

                suggestions.append(OptimizationSuggestion(
                    type="use_local",
                    title=f"Switch to local Ollama for some tasks",
                    description=f"You've spent ${provider_cost:.2f} on {provider}. "
                               f"Consider using Ollama (local, free) for simple tasks.",
                    potential_savings=savings,
                    potential_savings_percent=savings_percent,
                    priority=1 if provider_cost > 5.0 else 2,
                ))

            # Check for expensive models
            avg_cost = stats["avg_cost_per_request"]
            if avg_cost > 0.10:  # $0.10 per request
                # Suggest cheaper model
                cheapest_model = self.pricing.get_cheapest_model(provider)

                if cheapest_model:
                    suggestions.append(OptimizationSuggestion(
                        type="model_downgrade",
                        title=f"Consider using cheaper {provider} models",
                        description=f"Average cost per request is ${avg_cost:.2f}. "
                                   f"Try using {cheapest_model} for simpler tasks.",
                        potential_savings=avg_cost * 0.5 * stats["request_count"],
                        potential_savings_percent=50.0,
                        priority=2,
                    ))

        # Check if using multiple cloud providers inefficiently
        cloud_providers = [p for p in provider_stats if p != "ollama"]
        if len(cloud_providers) > 1:
            # Find cheapest cloud provider
            cheapest = min(
                cloud_providers,
                key=lambda p: provider_stats[p]["avg_cost_per_request"],
            )

            # Calculate potential savings
            potential_savings = sum(
                provider_stats[p]["total_cost"] -
                (provider_stats[p]["request_count"] * provider_stats[cheapest]["avg_cost_per_request"])
                for p in cloud_providers
                if p != cheapest
            )

            if potential_savings > 0:
                suggestions.append(OptimizationSuggestion(
                    type="provider_consolidation",
                    title=f"Consolidate to {cheapest} for better rates",
                    description=f"{cheapest} has the lowest average cost per request. "
                               f"Consider using it as primary provider.",
                    potential_savings=potential_savings,
                    potential_savings_percent=(potential_savings / total_cost) * 100,
                    priority=2,
                ))

        # Sort by priority and potential savings
        suggestions.sort(key=lambda x: (x.priority, -x.potential_savings))

        return suggestions

    def recommend_provider_for_task(
        self,
        task_type: str,
        estimated_tokens: int,
        quality_preference: str = "balanced",
    ) -> Tuple[str, str]:
        """Recommend provider and model for a specific task.

        Args:
            task_type: Type of task (e.g., "code", "chat", "analysis")
            estimated_tokens: Estimated token usage
            quality_preference: "speed", "quality", "cost", or "balanced"

        Returns:
            Tuple of (provider, model)
        """
        # Task-specific recommendations
        if quality_preference == "cost":
            # Always prefer local if available
            return ("ollama", "llama3.1")

        if quality_preference == "speed":
            # Fast models
            if task_type == "code":
                return ("anthropic", "claude-haiku-4")
            return ("openai", "gpt-4o-mini")

        if quality_preference == "quality":
            # Best quality regardless of cost
            if task_type == "code":
                return ("anthropic", "claude-sonnet-4")
            return ("anthropic", "claude-opus-4")

        # Balanced approach
        if estimated_tokens < 1000:
            # Small task - use fast/cheap
            return ("anthropic", "claude-haiku-4")
        elif estimated_tokens < 10000:
            # Medium task - balanced
            return ("anthropic", "claude-sonnet-4")
        else:
            # Large task - consider cost
            return ("ollama", "llama3.1")

    def estimate_request_cost(
        self,
        provider: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
    ) -> Dict[str, Any]:
        """Estimate cost for a request and provide optimization info.

        Args:
            provider: Provider name
            model: Model name
            input_tokens: Input tokens
            output_tokens: Output tokens

        Returns:
            Dictionary with cost and optimization suggestions
        """
        cost = self.pricing.calculate_cost(provider, model, input_tokens, output_tokens)

        # Get alternatives
        alternatives = []

        # Check other providers
        costs = self.pricing.compare_costs(input_tokens, output_tokens)

        for alt_provider, models in costs.items():
            for alt_model, alt_cost in models.items():
                if alt_provider == provider and alt_model == model:
                    continue

                savings = cost - alt_cost
                if savings > 0:
                    alternatives.append({
                        "provider": alt_provider,
                        "model": alt_model,
                        "cost": alt_cost,
                        "savings": savings,
                        "savings_percent": (savings / cost) * 100,
                    })

        # Sort alternatives by cost
        alternatives.sort(key=lambda x: x["cost"])

        return {
            "provider": provider,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "estimated_cost": cost,
            "cheaper_alternatives": alternatives[:3],  # Top 3
        }

    def detect_expensive_patterns(
        self,
        agent_stats: Dict[str, Any],
        threshold_cost_per_request: float = 0.05,
    ) -> List[str]:
        """Detect expensive usage patterns.

        Args:
            agent_stats: Agent statistics
            threshold_cost_per_request: Cost threshold for flagging

        Returns:
            List of warning messages
        """
        warnings = []

        for agent, stats in agent_stats.items():
            avg_cost = stats["avg_cost_per_request"]

            if avg_cost > threshold_cost_per_request:
                warnings.append(
                    f"Agent '{agent}' has high average cost per request: ${avg_cost:.2f}"
                )

            # Check for very high token usage
            avg_tokens = stats["avg_tokens_per_request"]
            if avg_tokens > 50000:
                warnings.append(
                    f"Agent '{agent}' uses very large contexts: {avg_tokens:.0f} tokens/request"
                )

        return warnings
