"""Card and deck management for Catan."""

import random
from collections import Counter
from typing import TYPE_CHECKING

from catan.domain.common import DevCardType, Resource

if TYPE_CHECKING:
    from catan.engine.randomness import RandomGenerator


class Deck:
    """A deck of development cards."""

    def __init__(self, rng: "RandomGenerator | None" = None) -> None:
        """Initialize a standard development card deck."""
        # Standard Catan deck: 25 cards
        # 14 Knight cards, 5 Victory Point cards, 2 Road Building, 2 Monopoly, 2 Year of Plenty
        self._cards = (
            [DevCardType.KNIGHT] * 14 +
            [DevCardType.VICTORY_POINT] * 5 +
            [DevCardType.ROAD_BUILDING] * 2 +
            [DevCardType.MONOPOLY] * 2 +
            [DevCardType.YEAR_OF_PLENTY] * 2
        )
        if rng:
            rng.shuffle(self._cards)
        else:
            random.shuffle(self._cards)

    def draw(self) -> DevCardType | None:
        """Draw a card from the deck. Returns None if empty."""
        if self._cards:
            return self._cards.pop()
        return None

    def size(self) -> int:
        """Return number of cards remaining."""
        return len(self._cards)


class Bank:
    """The bank manages resource cards."""

    def __init__(self) -> None:
        """Initialize bank with infinite resources (for simplicity)."""
        # For a full implementation, you could limit the bank
        # Standard game has 19 of each resource
        self._resources = Counter({
            Resource.WOOD: 19,
            Resource.BRICK: 19,
            Resource.SHEEP: 19,
            Resource.WHEAT: 19,
            Resource.ORE: 19,
        })

    def can_give(self, resources: Counter[Resource]) -> bool:
        """Check if bank has enough resources."""
        for resource, amount in resources.items():
            if self._resources.get(resource, 0) < amount:
                return False
        return True

    def give(self, resources: Counter[Resource]) -> bool:
        """Give resources from bank. Returns success."""
        if not self.can_give(resources):
            return False
        for resource, amount in resources.items():
            self._resources[resource] -= amount
        return True

    def take(self, resources: Counter[Resource]) -> None:
        """Take resources (add to bank)."""
        self._resources.update(resources)

    def count(self, resource: Resource) -> int:
        """Return count of a specific resource in bank."""
        return self._resources.get(resource, 0)

    def to_dict(self) -> dict:
        """Return bank state as dict."""
        return {r.value: self._resources.get(r, 0) for r in Resource.all()}