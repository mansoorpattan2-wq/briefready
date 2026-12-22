"""Abstract BaseAgent enforcing typed inputs/outputs and strict separation of concerns."""

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from pydantic import BaseModel

InputT = TypeVar("InputT", bound=BaseModel)
OutputT = TypeVar("OutputT", bound=BaseModel)


class BaseAgent(ABC, Generic[InputT, OutputT]):
    """
    Base class for all BriefReady 2.5 specialized agents.

    Agents only interpret inputs via a provider-independent StructuredLLMAdapter.
    Deterministic validators always retain veto authority over agent outputs.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Stable identifier used in execution traces."""

    @abstractmethod
    async def run(self, payload: InputT) -> OutputT:
        """Execute the agent's single bounded responsibility."""
