"""Base agent class with common functionality."""

import logging
from typing import Optional
from pathlib import Path

from utils.config_loader import get_config
from utils.llm_tracker import get_usage_tracker


class BaseAgent:
    """Base class for all agents."""

    def __init__(self, agent_name: str):
        """
        Initialize base agent.

        Args:
            agent_name: Name of the agent (for logging and tracking)
        """
        self.agent_name = agent_name
        self.config = get_config()
        self.usage_tracker = get_usage_tracker()

        # Setup logging
        self.logger = self._setup_logger()

        # Load agent-specific config
        system_config = self.config.get_system_config()
        self.agent_config = system_config.agents.get(
            self._get_config_key(),
            {}
        )

        self.logger.info(f"{self.agent_name} initialized")

    def _get_config_key(self) -> str:
        """
        Get configuration key for this agent.

        Override in subclasses to map to correct config section.
        Default: converts "MarketResearchAgent" -> "market_research"
        """
        # Remove "Agent" suffix and convert to snake_case
        name = self.agent_name.replace("Agent", "")

        # Simple camelCase to snake_case conversion
        result = []
        for i, char in enumerate(name):
            if char.isupper() and i > 0:
                result.append('_')
            result.append(char.lower())

        return ''.join(result)

    def _setup_logger(self) -> logging.Logger:
        """Setup logger for this agent."""
        logger = logging.getLogger(f"agents.{self.agent_name}")

        if not logger.handlers:
            # Get logging config
            system_config = self.config.get_system_config()
            log_level = getattr(logging, system_config.agents.get('logging', {}).get('level', 'INFO'))

            # Console handler
            console_handler = logging.StreamHandler()
            console_handler.setLevel(log_level)

            # Formatter
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            console_handler.setFormatter(formatter)

            logger.addHandler(console_handler)
            logger.setLevel(log_level)

        return logger

    def log_error(self, message: str, exception: Optional[Exception] = None):
        """
        Log error with optional exception.

        Args:
            message: Error message
            exception: Exception object (if any)
        """
        if exception:
            self.logger.error(f"{message}: {exception}", exc_info=True)
        else:
            self.logger.error(message)

    def log_info(self, message: str, **kwargs):
        """
        Log info message with optional structured data.

        Args:
            message: Info message
            **kwargs: Additional structured data
        """
        if kwargs:
            self.logger.info(message, extra=kwargs)
        else:
            self.logger.info(message)

    def log_debug(self, message: str, **kwargs):
        """
        Log debug message with optional structured data.

        Args:
            message: Debug message
            **kwargs: Additional structured data
        """
        if kwargs:
            self.logger.debug(message, extra=kwargs)
        else:
            self.logger.debug(message)

    def get_llm_config(self) -> dict:
        """
        Get LLM configuration for this agent.

        Returns:
            Dictionary with model, max_tokens, temperature
        """
        return {
            'model': self.agent_config.get('llm_model', 'claude-sonnet-4'),
            'max_tokens': self.agent_config.get('max_tokens', 2000),
            'temperature': self.agent_config.get('temperature', 0.3)
        }
