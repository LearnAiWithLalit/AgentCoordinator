"""Provider package with comprehensive failover logic."""

from .analytics import FailoverAnalytics, FailoverEvent, FailoverReport, ProviderMetrics
from .base import (
    BaseProvider,
    ProviderError,
    ProviderErrorType,
    ProviderResponse,
    StreamChunk,
)
from .circuit_breaker import (
    CircuitBreakerConfig,
    CircuitBreakerStats,
    CircuitState,
    EnhancedCircuitBreaker,
)
from .enhanced_router import EnhancedProviderRouter, RoutingMode
from .failover_manager import (
    FailoverConfig,
    FailoverManager,
    FailoverStrategy,
    ProviderScore,
)
from .health_monitor import (
    HealthMonitor,
    HealthStatus,
    ProviderHealth,
    ResponseTimeTracker,
)
from .notifications import NotificationManager, NotificationType
from .quota_manager import QuotaLimits, QuotaManager, QuotaStatus, QuotaUsage
from .retry_handler import RetryConfig, RetryHandler, MultiProviderRetryHandler
from .router import CircuitBreaker, ProviderRouter
from .openrouter import OpenRouterProvider, ModelInfo as OpenRouterModelInfo
from .omniroute import OmnirouteProvider, ModelInfo as OmnirouteModelInfo
from .model_selector import ModelSelector, TaskType, ComplexityLevel, AutoSelector
from .model_cache import ModelCache, CachedModelProvider

__all__ = [
    # Base classes
    "BaseProvider",
    "ProviderError",
    "ProviderErrorType",
    "ProviderResponse",
    "StreamChunk",
    # Router
    "ProviderRouter",
    "EnhancedProviderRouter",
    "RoutingMode",
    "CircuitBreaker",
    # OpenRouter
    "OpenRouterProvider",
    "OpenRouterModelInfo",
    # Omniroute
    "OmnirouteProvider",
    "OmnirouteModelInfo",
    "ModelInfo",
    "ModelSelector",
    "TaskType",
    "ComplexityLevel",
    "AutoSelector",
    "ModelCache",
    "CachedModelProvider",
    # Enhanced Circuit Breaker
    "EnhancedCircuitBreaker",
    "CircuitBreakerConfig",
    "CircuitBreakerStats",
    "CircuitState",
    # Failover Manager
    "FailoverManager",
    "FailoverConfig",
    "FailoverStrategy",
    "ProviderScore",
    # Health Monitor
    "HealthMonitor",
    "HealthStatus",
    "ProviderHealth",
    "ResponseTimeTracker",
    # Retry Handler
    "RetryHandler",
    "RetryConfig",
    "MultiProviderRetryHandler",
    # Quota Manager
    "QuotaManager",
    "QuotaLimits",
    "QuotaUsage",
    "QuotaStatus",
    # Notifications
    "NotificationManager",
    "NotificationType",
    # Analytics
    "FailoverAnalytics",
    "FailoverEvent",
    "FailoverReport",
    "ProviderMetrics",
]
