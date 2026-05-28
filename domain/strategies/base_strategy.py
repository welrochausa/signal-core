from abc import ABC, abstractmethod


class BaseStrategy(ABC):
    name: str

    @abstractmethod
    def get_prompt(self) -> str:
        """Load and return the full prompt text for this strategy."""

    @abstractmethod
    def format_message(self, analysis: dict) -> str:
        """Format analysis dict into a human-readable alert message."""
