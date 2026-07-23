"""Pricing database for AI providers."""

from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class ModelPricing:
    """Pricing information for a model."""

    input_price: float  # Price per token (input)
    output_price: float  # Price per token (output)
    currency: str = "USD"


# Current pricing as of July 2026
PRICING: Dict[str, Dict[str, ModelPricing]] = {
    "anthropic": {
        "claude-opus-4": ModelPricing(input_price=0.000015, output_price=0.000075),
        "claude-sonnet-4": ModelPricing(input_price=0.000003, output_price=0.000015),
        "claude-haiku-4": ModelPricing(input_price=0.00000025, output_price=0.00000125),
        # Legacy models
        "claude-3-5-sonnet-20241022": ModelPricing(input_price=0.000003, output_price=0.000015),
        "claude-3-opus-20240229": ModelPricing(input_price=0.000015, output_price=0.000075),
        "claude-3-sonnet-20240229": ModelPricing(input_price=0.000003, output_price=0.000015),
        "claude-3-haiku-20240307": ModelPricing(input_price=0.00000025, output_price=0.00000125),
    },
    "openai": {
        "gpt-4": ModelPricing(input_price=0.00003, output_price=0.00006),
        "gpt-4-turbo": ModelPricing(input_price=0.00001, output_price=0.00003),
        "gpt-4o": ModelPricing(input_price=0.000005, output_price=0.000015),
        "gpt-4o-mini": ModelPricing(input_price=0.00000015, output_price=0.0000006),
        "gpt-3.5-turbo": ModelPricing(input_price=0.0000005, output_price=0.0000015),
        "gpt-3.5-turbo-16k": ModelPricing(input_price=0.000003, output_price=0.000004),
    },
    "ollama": {
        # Ollama is free (local)
        "default": ModelPricing(input_price=0.0, output_price=0.0),
        "llama3.1": ModelPricing(input_price=0.0, output_price=0.0),
        "llama3.1:70b": ModelPricing(input_price=0.0, output_price=0.0),
        "llama3.1:405b": ModelPricing(input_price=0.0, output_price=0.0),
        "mistral": ModelPricing(input_price=0.0, output_price=0.0),
        "codellama": ModelPricing(input_price=0.0, output_price=0.0),
    },
}


# Model aliases for easier lookup
MODEL_ALIASES: Dict[str, str] = {
    # Anthropic
    "opus": "claude-opus-4",
    "sonnet": "claude-sonnet-4",
    "haiku": "claude-haiku-4",
    "claude-3-5-sonnet": "claude-3-5-sonnet-20241022",
    "claude-3-opus": "claude-3-opus-20240229",
    "claude-3-sonnet": "claude-3-sonnet-20240229",
    "claude-3-haiku": "claude-3-haiku-20240307",

    # OpenAI
    "gpt4": "gpt-4",
    "gpt4-turbo": "gpt-4-turbo",
    "gpt4o": "gpt-4o",
    "gpt4o-mini": "gpt-4o-mini",
    "gpt35": "gpt-3.5-turbo",

    # Ollama
    "llama": "llama3.1",
}


class PricingDatabase:
    """Database for model pricing information."""

    def __init__(self, custom_pricing: Optional[Dict] = None):
        """Initialize pricing database.

        Args:
            custom_pricing: Optional custom pricing to override defaults
        """
        self.pricing = PRICING.copy()

        if custom_pricing:
            # Merge custom pricing
            for provider, models in custom_pricing.items():
                if provider not in self.pricing:
                    self.pricing[provider] = {}

                for model, prices in models.items():
                    if isinstance(prices, dict):
                        self.pricing[provider][model] = ModelPricing(**prices)
                    else:
                        self.pricing[provider][model] = prices

    def get_pricing(self, provider: str, model: str) -> Optional[ModelPricing]:
        """Get pricing for a specific model.

        Args:
            provider: Provider name (e.g., "anthropic")
            model: Model name (e.g., "claude-opus-4")

        Returns:
            ModelPricing object or None if not found
        """
        # Normalize provider name
        provider = provider.lower()

        # Try direct lookup
        if provider in self.pricing:
            # Check for exact model match
            if model in self.pricing[provider]:
                return self.pricing[provider][model]

            # Check aliases
            if model in MODEL_ALIASES:
                aliased_model = MODEL_ALIASES[model]
                if aliased_model in self.pricing[provider]:
                    return self.pricing[provider][aliased_model]

            # For ollama, return default pricing
            if provider == "ollama":
                return self.pricing["ollama"]["default"]

        return None

    def calculate_cost(
        self,
        provider: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
    ) -> float:
        """Calculate cost for token usage.

        Args:
            provider: Provider name
            model: Model name
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Total cost in USD
        """
        pricing = self.get_pricing(provider, model)

        if not pricing:
            # Unknown model - return 0 cost
            return 0.0

        input_cost = input_tokens * pricing.input_price
        output_cost = output_tokens * pricing.output_price

        return input_cost + output_cost

    def get_cheapest_model(self, provider: str) -> Optional[str]:
        """Get the cheapest model for a provider.

        Args:
            provider: Provider name

        Returns:
            Model name or None
        """
        if provider not in self.pricing:
            return None

        models = self.pricing[provider]
        if not models:
            return None

        # Sort by average of input + output price
        cheapest = min(
            models.items(),
            key=lambda x: (x[1].input_price + x[1].output_price) / 2
        )

        return cheapest[0]

    def compare_costs(
        self,
        input_tokens: int,
        output_tokens: int,
        providers: Optional[list[str]] = None,
    ) -> Dict[str, Dict[str, float]]:
        """Compare costs across providers and models.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            providers: Optional list of providers to compare (default: all)

        Returns:
            Dictionary mapping provider -> model -> cost
        """
        if providers is None:
            providers = list(self.pricing.keys())

        results = {}

        for provider in providers:
            if provider not in self.pricing:
                continue

            results[provider] = {}

            for model in self.pricing[provider]:
                cost = self.calculate_cost(provider, model, input_tokens, output_tokens)
                results[provider][model] = cost

        return results


# Global instance
_pricing_db: Optional[PricingDatabase] = None


def get_pricing(custom_pricing: Optional[Dict] = None) -> PricingDatabase:
    """Get the global pricing database instance.

    Args:
        custom_pricing: Optional custom pricing to override defaults

    Returns:
        PricingDatabase instance
    """
    global _pricing_db

    if _pricing_db is None:
        _pricing_db = PricingDatabase(custom_pricing)

    return _pricing_db


def format_cost(cost: float, currency: str = "USD") -> str:
    """Format cost for display.

    Args:
        cost: Cost amount
        currency: Currency code

    Returns:
        Formatted string (e.g., "$0.0023", "$1.50")
    """
    if currency == "USD":
        symbol = "$"
    else:
        symbol = currency + " "

    if cost < 0.01:
        return f"{symbol}{cost:.4f}"
    return f"{symbol}{cost:.2f}"
