"""Player state management."""

from collections import Counter
from typing import TYPE_CHECKING

from catan.domain.common import (
    BUILD_COSTS,
    DEV_CARD_COST,
    LARGEST_ARMY_MIN,
    PieceType,
    Resource,
    STARTING_CITIES,
    STARTING_ROADS,
    STARTING_SETTLEMENTS,
)

if TYPE_CHECKING:
    from catan.domain.cards import DevCardType


class Player:
    """Represents a Catan player."""

    def __init__(self, player_id: int, name: str, color: str) -> None:
        """Initialize a player."""
        self.player_id = player_id
        self.name = name
        self.color = color

        # Resources
        self.resources: Counter[Resource] = Counter()

        # Development cards
        self.dev_cards: list["DevCardType"] = []
        self.dev_cards_played_this_turn: list["DevCardType"] = []
        self.knights_played = 0

        # Pieces remaining
        self.roads_remaining = STARTING_ROADS
        self.settlements_remaining = STARTING_SETTLEMENTS
        self.cities_remaining = STARTING_CITIES

        # Victory points
        self.victory_points = 0  # Visible and hidden

    def add_resources(self, resources: Counter[Resource]) -> None:
        """Add resources to player's hand."""
        self.resources.update(resources)

    def remove_resources(self, resources: Counter[Resource]) -> bool:
        """Remove resources from player's hand. Returns success."""
        for resource, amount in resources.items():
            if self.resources.get(resource, 0) < amount:
                return False
        for resource, amount in resources.items():
            self.resources[resource] -= amount
            if self.resources[resource] == 0:
                del self.resources[resource]
        return True

    def can_afford(self, cost: dict[Resource, int]) -> bool:
        """Check if player can afford a cost."""
        for resource, amount in cost.items():
            if self.resources.get(resource, 0) < amount:
                return False
        return True

    def pay(self, cost: dict[Resource, int]) -> bool:
        """Pay resources. Returns success."""
        if not self.can_afford(cost):
            return False
        return self.remove_resources(Counter(cost))

    def has_resources_count(self) -> int:
        """Return total number of resource cards."""
        return sum(self.resources.values())

    def draw_dev_card(self, card_type: "DevCardType") -> None:
        """Add a development card."""
        self.dev_cards.append(card_type)

    def play_dev_card(self, card_type: "DevCardType") -> bool:
        """Play a development card. Returns success."""
        if card_type not in self.dev_cards:
            return False
        if card_type in self.dev_cards_played_this_turn:
            return False  # Can't play same card type twice in a turn
        self.dev_cards.remove(card_type)
        self.dev_cards_played_this_turn.append(card_type)
        if card_type == "knight":
            self.knights_played += 1
        return True

    def get_largest_army_points(self) -> int:
        """Get largest army bonus points."""
        return LARGEST_ARMY_MIN if self.knights_played >= LARGEST_ARMY_MIN else 0

    def use_piece(self, piece_type: PieceType) -> bool:
        """Use a piece. Returns success."""
        if piece_type == PieceType.ROAD and self.roads_remaining > 0:
            self.roads_remaining -= 1
            return True
        elif piece_type == PieceType.SETTLEMENT and self.settlements_remaining > 0:
            self.settlements_remaining -= 1
            return True
        elif piece_type == PieceType.CITY and self.cities_remaining > 0:
            self.cities_remaining -= 1
            return True
        return False

    def start_turn(self) -> None:
        """Reset turn-specific state."""
        self.dev_cards_played_this_turn.clear()

    def to_dict(self, include_hidden: bool = False) -> dict:
        """Return player state as dict."""
        result = {
            "player_id": self.player_id,
            "name": self.name,
            "color": self.color,
            "resources": {r.value: self.resources.get(r, 0) for r in Resource.all()},
            "dev_cards": len(self.dev_cards) if not include_hidden else [c.value for c in self.dev_cards],
            "knights_played": self.knights_played,
            "roads_remaining": self.roads_remaining,
            "settlements_remaining": self.settlements_remaining,
            "cities_remaining": self.cities_remaining,
        }
        if include_hidden:
            result["dev_cards_list"] = [c.value for c in self.dev_cards]
        return result