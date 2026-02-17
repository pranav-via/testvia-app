"""Serialization for saving and loading game state."""

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from catan.domain.game import Game


class GameSerializer:
    """Serialize and deserialize game state to/from JSON."""

    @staticmethod
    def serialize(game: "Game") -> str:
        """Serialize game state to JSON string."""
        return json.dumps(game.to_dict(), indent=2)

    @staticmethod
    def deserialize(json_str: str) -> dict:
        """Deserialize JSON string to dict."""
        return json.loads(json_str)

    @staticmethod
    def save_to_file(game: "Game", filepath: str) -> None:
        """Save game state to file."""
        with open(filepath, "w") as f:
            f.write(GameSerializer.serialize(game))

    @staticmethod
    def load_from_file(filepath: str) -> dict:
        """Load game state from file."""
        with open(filepath, "r") as f:
            return GameSerializer.deserialize(f.read())