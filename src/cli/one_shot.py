"""One-shot command execution."""

import asyncio
from typing import Optional

from ..config.manager import ConfigManager
from ..agents.coordinator import AgentCoordinator
from .provider_helpers import build_provider_router


async def execute_one_shot(
    message: str,
    agent_name: str = "chat",
    model: Optional[str] = None,
    mode: Optional[str] = None,
    verbose: bool = False,
) -> str:
    """Execute a one-shot command.

    Args:
        message: Message to send
        agent_name: Agent to use
        model: Optional model override
        mode: Optional mode override
        verbose: Enable verbose output

    Returns:
        Response text
    """
    # Initialize configuration
    config = ConfigManager()

    # Apply overrides
    if mode:
        config.set("mode", mode)
    if model:
        config.set("model", model)

    # Initialize coordinator
    # build_provider_router ensures config.settings is loaded
    provider_router = build_provider_router(config)
    coordinator = AgentCoordinator(config.settings, provider_router)  # type: ignore[arg-type]

    # Switch to specified agent
    await coordinator.switch_agent(agent_name)

    # Send message
    response = await coordinator.send_message(message)

    return response.get("content", "No response")
