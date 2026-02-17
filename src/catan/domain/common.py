"""Common enums and constants for Catan."""

from enum import Enum


class Resource(str, Enum):
    """Resource types in Catan."""
    WOOD = "wood"
    BRICK = "brick"
    SHEEP = "sheep"
    WHEAT = "wheat"
    ORE = "ore"

    @classmethod
    def all(cls) -> list["Resource"]:
        """Return all resource types."""
        return list(cls)


class DevCardType(str, Enum):
    """Development card types."""
    KNIGHT = "knight"
    VICTORY_POINT = "victory_point"
    ROAD_BUILDING = "road_building"
    MONOPOLY = "monopoly"
    YEAR_OF_PLENTY = "year_of_plenty"


class Terrain(str, Enum):
    """Hex terrain types."""
    HILLS = "hills"      # Brick
    MOUNTAINS = "mountains"  # Ore
    PASTURE = "pasture"  # Sheep
    FIELDS = "fields"    # Wheat
    FOREST = "forest"    # Wood
    DESERT = "desert"    # No resource


class Phase(str, Enum):
    """Game phases."""
    SETUP_ROUND_1 = "setup_round_1"
    SETUP_ROUND_2 = "setup_round_2"
    MAIN_TURN = "main_turn"
    DISCARDING = "discarding"
    ROBBING = "robbing"
    GAME_OVER = "game_over"


class PieceType(str, Enum):
    """Types of pieces players can build."""
    ROAD = "road"
    SETTLEMENT = "settlement"
    CITY = "city"


# Build costs
BUILD_COSTS = {
    PieceType.ROAD: {Resource.WOOD: 1, Resource.BRICK: 1},
    PieceType.SETTLEMENT: {Resource.WOOD: 1, Resource.BRICK: 1, Resource.SHEEP: 1, Resource.WHEAT: 1},
    PieceType.CITY: {Resource.WHEAT: 2, Resource.ORE: 3},
}
DEV_CARD_COST = {Resource.SHEEP: 1, Resource.WHEAT: 1, Resource.ORE: 1}

# Starting resources per player
STARTING_RESOURCES = 0  # Resources are granted during setup
STARTING_ROADS = 15
STARTING_SETTLEMENTS = 5
STARTING_CITIES = 4

# Victory points to win
VICTORY_POINTS_TO_WIN = 10

# Special victory points
LARGEST_ARMY_VP = 2
LONGEST_ROAD_VP = 2

# Threshold for discarding on 7
DISCARD_THRESHOLD = 7

# Knight cards needed for largest army
LARGEST_ARMY_MIN = 3