"""Game pieces - roads, settlements, cities."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from catan.domain.common import PieceType


class Node:
    """Represents an intersection where a settlement or city can be built."""

    def __init__(self, node_id: str) -> None:
        """Initialize a node."""
        self.node_id = node_id
        self.owner: int | None = None  # Player ID
        self.piece_type: "PieceType | None" = None  # SETTLEMENT or CITY
        self.neighbors: list[str] = []  # Adjacent node IDs (connected by edges)

    def add_neighbor(self, node_id: str) -> None:
        """Add a neighboring node."""
        if node_id not in self.neighbors:
            self.neighbors.append(node_id)

    def has_piece(self) -> bool:
        """Check if node has a piece."""
        return self.owner is not None

    def has_settlement(self) -> bool:
        """Check if node has a settlement."""
        return self.piece_type == "settlement"

    def has_city(self) -> bool:
        """Check if node has a city."""
        return self.piece_type == "city"

    def can_upgrade_to_city(self, player_id: int) -> bool:
        """Check if player can upgrade to city."""
        return (self.owner == player_id and
                self.piece_type == "settlement")

    def place_settlement(self, player_id: int) -> bool:
        """Place a settlement. Returns success."""
        if self.has_piece():
            return False
        self.owner = player_id
        self.piece_type = "settlement"
        return True

    def upgrade_to_city(self, player_id: int) -> bool:
        """Upgrade to city. Returns success."""
        if not self.can_upgrade_to_city(player_id):
            return False
        self.piece_type = "city"
        return True

    def get_victory_points(self) -> int:
        """Get victory points from this piece."""
        if self.piece_type == "city":
            return 2
        elif self.piece_type == "settlement":
            return 1
        return 0

    def to_dict(self) -> dict:
        """Return node as dict."""
        return {
            "node_id": self.node_id,
            "owner": self.owner,
            "piece_type": self.piece_type.value if self.piece_type else None,
            "neighbors": self.neighbors,
        }


class Edge:
    """Represents a road connection between two nodes."""

    def __init__(self, edge_id: str, node_a: str, node_b: str) -> None:
        """Initialize an edge."""
        self.edge_id = edge_id
        self.node_a = node_a
        self.node_b = node_b
        self.owner: int | None = None  # Player ID

    def has_road(self) -> bool:
        """Check if edge has a road."""
        return self.owner is not None

    def place_road(self, player_id: int) -> bool:
        """Place a road. Returns success."""
        if self.has_road():
            return False
        self.owner = player_id
        return True

    def connects_to(self, node_id: str) -> bool:
        """Check if edge connects to a node."""
        return self.node_a == node_id or self.node_b == node_id

    def get_other_node(self, node_id: str) -> str | None:
        """Get the other node connected by this edge."""
        if self.node_a == node_id:
            return self.node_b
        elif self.node_b == node_id:
            return self.node_a
        return None

    def to_dict(self) -> dict:
        """Return edge as dict."""
        return {
            "edge_id": self.edge_id,
            "node_a": self.node_a,
            "node_b": self.node_b,
            "owner": self.owner,
        }