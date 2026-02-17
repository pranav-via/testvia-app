"""Game action definitions and results."""

from dataclasses import dataclass, field
from typing import Any

from catan.domain.common import Resource


@dataclass
class ActionResult:
    """Result of a game action."""
    success: bool
    message: str
    data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def success_result(cls, message: str, data: dict[str, Any] | None = None) -> "ActionResult":
        """Create a successful action result."""
        return cls(success=True, message=message, data=data or {})

    @classmethod
    def failure_result(cls, message: str) -> "ActionResult":
        """Create a failed action result."""
        return cls(success=False, message=message)


@dataclass
class RollResult:
    """Result of a dice roll."""
    roll: int
    robber_active: bool
    payouts: dict[int, dict[str, int]] = field(default_factory=dict)  # player_id -> {resource: amount}
    players_to_discard: list[int] = field(default_factory=list)


@dataclass
class TradeResult:
    """Result of a trade."""
    success: bool
    message: str
    player_resources_after: dict[str, int]


@dataclass
class BuildResult:
    """Result of a build action."""
    success: bool
    message: str
    piece_type: str | None = None
    piece_id: str | None = None


@dataclass
class RobberResult:
    """Result of robber action."""
    success: bool
    message: str
    hex_id: str
    stolen_from: int | None = None
    stolen_resource: Resource | None = None


@dataclass
class DevCardResult:
    """Result of development card actions."""
    success: bool
    message: str
    card_type: str | None = None
    cards_remaining: int = 0