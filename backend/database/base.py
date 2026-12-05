"""Storage interfaces.

Read paths depend only on MessageReader; write paths only on MessageWriter.
AbstractStorageAdapter is for classes that do both (SQLiteAdapter, InMemoryAdapter).
"""
from abc import ABC, abstractmethod

from services.models import Turn


# Interface Segregation: one method is the whole point of this interface.
class MessageReader(ABC):  # pylint: disable=too-few-public-methods
    @abstractmethod
    async def get_turns(self, session_id: str) -> list[Turn]:
        """Return the session's turns ordered by index; [] for an unknown session."""


# Interface Segregation: one method is the whole point of this interface.
class MessageWriter(ABC):  # pylint: disable=too-few-public-methods
    @abstractmethod
    async def add_turn(self, session_id: str, turn: Turn) -> int:
        """Store the turn (same index replaces the old one); return the session's turn count."""


# Abstract by design: it combines the two interfaces; concrete adapters implement both methods.
class AbstractStorageAdapter(MessageReader, MessageWriter):  # pylint: disable=abstract-method
    """A storage backend that can both read and write turns."""
