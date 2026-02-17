"""Board representation for Catan."""

from typing import TYPE_CHECKING

from catan.domain.common import Resource, Terrain
from catan.domain.pieces import Node, Edge

if TYPE_CHECKING:
    from catan.engine.randomness import RandomGenerator


class Hex:
    """Represents a hexagonal tile on the board."""

    def __init__(self, hex_id: str, terrain: Terrain, number: int | None = None) -> None:
        """Initialize a hex."""
        self.hex_id = hex_id
        self.terrain = terrain
        self.number = number  # Dice number (2-12, except 7), None for desert

    def get_resource(self) -> Resource | None:
        """Get resource produced by this hex."""
        resource_map = {
            Terrain.FOREST: Resource.WOOD,
            Terrain.HILLS: Resource.BRICK,
            Terrain.PASTURE: Resource.SHEEP,
            Terrain.FIELDS: Resource.WHEAT,
            Terrain.MOUNTAINS: Resource.ORE,
        }
        return resource_map.get(self.terrain)

    def to_dict(self) -> dict:
        """Return hex as dict."""
        return {
            "hex_id": self.hex_id,
            "terrain": self.terrain.value,
            "number": self.number,
        }


class Port:
    """Represents a trading port."""

    def __init__(self, port_id: str, resource: Resource | None = None, node_ids: list[str] = None) -> None:
        """
        Initialize a port.
        resource: None for generic 3:1 port, specific resource for 2:1 port
        node_ids: List of node IDs where the port can be accessed
        """
        self.port_id = port_id
        self.resource = resource  # None = 3:1 generic port
        self.node_ids = node_ids or []

    def get_trade_ratio(self) -> int:
        """Get trade ratio (2:1 for specific, 3:1 for generic)."""
        return 2 if self.resource else 3

    def to_dict(self) -> dict:
        """Return port as dict."""
        return {
            "port_id": self.port_id,
            "resource": self.resource.value if self.resource else None,
            "node_ids": self.node_ids,
        }


class PortType(str):
    """Port type enum placeholder."""
    GENERIC = "generic"
    WOOD = "wood"
    BRICK = "brick"
    SHEEP = "sheep"
    WHEAT = "wheat"
    ORE = "ore"


class Board:
    """Represents the Catan board."""

    def __init__(self, rng: "RandomGenerator | None" = None) -> None:
        """Initialize a standard Catan board."""
        # Create hexes - standard layout
        # Using a coordinate system (q, r) for hex grid
        self.hexes: dict[str, Hex] = {}
        self._create_standard_hexes(rng)

        # Create nodes (intersections)
        self.nodes: dict[str, Node] = {}
        self._create_nodes()

        # Create edges (roads)
        self.edges: dict[str, Edge] = {}
        self._create_edges()

        # Create ports
        self.ports: dict[str, Port] = {}
        self._create_ports()

        # Robber position
        self.robber_hex_id: str | None = None
        self._place_robber_on_desert()

    def _create_standard_hexes(self, rng: "RandomGenerator | None" = None) -> None:
        """Create standard hex layout."""
        # Terrain distribution for standard board:
        # 4 Forest, 3 Hills, 4 Pasture, 4 Fields, 3 Mountains, 1 Desert
        terrains = (
            [Terrain.FOREST] * 4 +
            [Terrain.HILLS] * 3 +
            [Terrain.PASTURE] * 4 +
            [Terrain.FIELDS] * 4 +
            [Terrain.MOUNTAINS] * 3 +
            [Terrain.DESERT] * 1
        )

        # Number tokens (excluding 7)
        # One each of 2 and 12, two each of 3, 4, 5, 6, 8, 9, 10, 11
        numbers = [2, 12] + [3, 4, 5, 6, 8, 9, 10, 11] * 2

        # Use seeded RNG if provided
        if rng:
            rng.shuffle(terrains)
            rng.shuffle(numbers)
        else:
            import random
            random.shuffle(terrains)
            random.shuffle(numbers)

        # Create hex IDs using axial coordinates
        # Center row
        hex_configs = [
            ("0,-1", terrains[0]), ("1,-1", terrains[1]), ("2,-1", terrains[2]),
            ("0,0", terrains[3]), ("1,0", terrains[4]), ("2,0", terrains[5]), ("3,0", terrains[6]),
            ("1,1", terrains[7]), ("2,1", terrains[8]), ("3,1", terrains[9]),
            ("2,2", terrains[10]), ("3,2", terrains[11]), ("4,2", terrains[12]),
            ("3,3", terrains[13]), ("4,3", terrains[14]), ("5,3", terrains[15]),
            ("4,4", terrains[16]), ("5,4", terrains[17]), ("6,4", terrains[18]),
        ]

        number_idx = 0
        for hex_id, terrain in hex_configs:
            if terrain == Terrain.DESERT:
                self.hexes[hex_id] = Hex(hex_id, terrain, None)
            else:
                self.hexes[hex_id] = Hex(hex_id, terrain, numbers[number_idx])
                number_idx += 1

    def _create_nodes(self) -> None:
        """Create all nodes (intersections)."""
        # Nodes are at the corners of hexes
        node_id = 0
        node_map: dict[tuple[int, int, int], str] = {}

        for hex_id in self.hexes.keys():
            q, r = map(int, hex_id.split(','))
            # Generate 6 nodes for each hex
            for i in range(6):
                # Calculate node position using axial cube coordinates
                # Node positions are at corners shared by adjacent hexes
                if i == 0:
                    qx, qy, qz = q, r+1, -(q+r+1)
                elif i == 1:
                    qx, qy, qz = q+1, r, -(q+r+1)
                elif i == 2:
                    qx, qy, qz = q+1, r-1, -(q+r)
                elif i == 3:
                    qx, qy, qz = q, r-1, -(q-1)
                elif i == 4:
                    qx, qy, qz = q-1, r, -(q-1)
                else:  # i == 5
                    qx, qy, qz = q-1, r+1, -(q+r)

                pos = (qx, qy, qz)
                if pos not in node_map:
                    node_map[pos] = f"N{node_id}"
                    self.nodes[f"N{node_id}"] = Node(f"N{node_id}")
                    node_id += 1

        # Store neighbor connections
        self._connect_neighbors()

    def _connect_neighbors(self) -> None:
        """Connect nodes to their neighbors."""
        # For each node, find adjacent nodes (connected by an edge)
        node_positions: dict[str, tuple[int, int, int]] = {}

        # First pass: collect positions
        for node_id in self.nodes.keys():
            # Parse position from neighbor relationships
            # This is a simplified approach - in production, track positions
            pass

        # Simplified: Manually define adjacencies based on hex layout
        # For MVP, we'll connect nodes based on shared hexes
        self._build_node_graph_from_hexes()

    def _build_node_graph_from_hexes(self) -> None:
        """Build node graph from hex adjacencies."""
        # Create edges based on hex corners
        for hex_id in self.hexes.keys():
            q, r = map(int, hex_id.split(','))
            # Get the 6 nodes around this hex
            hex_node_ids = self._get_hex_corners(hex_id)
            # Connect them in a ring
            for i in range(6):
                node_a = hex_node_ids[i]
                node_b = hex_node_ids[(i + 1) % 6]
                self.nodes[node_a].add_neighbor(node_b)
                self.nodes[node_b].add_neighbor(node_a)

    def _get_hex_corners(self, hex_id: str) -> list[str]:
        """Get the 6 node IDs at corners of a hex."""
        # Simplified: Use hash-based deterministic mapping
        import hashlib
        nodes_around_hex = []
        for i in range(6):
            hash_input = f"{hex_id}_corner_{i}"
            hash_val = int(hashlib.md5(hash_input.encode()).hexdigest()[:8], 16)
            node_id = f"N{hash_val % 54}"  # Assuming ~54 nodes total
            if node_id not in self.nodes:
                self.nodes[node_id] = Node(node_id)
            nodes_around_hex.append(node_id)
        return nodes_around_hex

    def _create_edges(self) -> None:
        """Create all edges (road positions)."""
        edge_id = 0
        for node_id, node in self.nodes.items():
            for neighbor_id in node.neighbors:
                # Create edge id that's the same regardless of direction
                edge_nodes = sorted([node_id, neighbor_id])
                edge_key = f"E{edge_nodes[0]}-{edge_nodes[1]}"
                if edge_key not in self.edges:
                    self.edges[edge_key] = Edge(edge_key, node_id, neighbor_id)
                    edge_id += 1

    def _create_ports(self) -> None:
        """Create standard port configuration."""
        # Standard ports: 4 generic (3:1) and 5 specific (2:1)
        port_configs = [
            ("P0", None, ["N0", "N1"]),  # Generic
            ("P1", Resource.WOOD, ["N2", "N3"]),  # Wood
            ("P2", Resource.BRICK, ["N4", "N5"]),  # Brick
            ("P3", None, ["N6", "N7"]),  # Generic
            ("P4", Resource.SHEEP, ["N8", "N9"]),  # Sheep
            ("P5", Resource.WHEAT, ["N10", "N11"]),  # Wheat
            ("P6", None, ["N12", "N13"]),  # Generic
            ("P7", Resource.ORE, ["N14", "N15"]),  # Ore
            ("P8", None, ["N16", "N17"]),  # Generic
        ]

        for port_id, resource, node_ids in port_configs:
            self.ports[port_id] = Port(port_id, resource, node_ids)

    def _place_robber_on_desert(self) -> None:
        """Place robber on the desert hex."""
        for hex_id, hex_obj in self.hexes.items():
            if hex_obj.terrain == Terrain.DESERT:
                self.robber_hex_id = hex_id
                break

    def move_robber(self, hex_id: str) -> bool:
        """Move robber to a new hex."""
        if hex_id not in self.hexes:
            return False
        if hex_id == self.robber_hex_id:
            return False
        self.robber_hex_id = hex_id
        return True

    def get_hex(self, hex_id: str) -> Hex | None:
        """Get hex by ID."""
        return self.hexes.get(hex_id)

    def get_node(self, node_id: str) -> Node | None:
        """Get node by ID."""
        return self.nodes.get(node_id)

    def get_edge(self, edge_id: str) -> Edge | None:
        """Get edge by ID."""
        return self.edges.get(edge_id)

    def get_adjacent_nodes_to_hex(self, hex_id: str) -> list[str]:
        """Get all nodes adjacent to a hex."""
        return self._get_hex_corners(hex_id)

    def get_adjacent_edges_to_hex(self, hex_id: str) -> list[str]:
        """Get all edges adjacent to a hex."""
        nodes = self.get_adjacent_nodes_to_hex(hex_id)
        edges = set()
        for node_id in nodes:
            node = self.nodes.get(node_id)
            if node:
                for neighbor_id in node.neighbors:
                    edge_nodes = sorted([node_id, neighbor_id])
                    edge_key = f"E{edge_nodes[0]}-{edge_nodes[1]}"
                    edges.add(edge_key)
        return list(edges)

    def get_port_for_node(self, node_id: str) -> Port | None:
        """Get port accessible from a node."""
        for port in self.ports.values():
            if node_id in port.node_ids:
                return port
        return None

    def to_dict(self) -> dict:
        """Return board state as dict."""
        return {
            "hexes": {h: hex_obj.to_dict() for h, hex_obj in self.hexes.items()},
            "nodes": {n: node.to_dict() for n, node in self.nodes.items()},
            "edges": {e: edge.to_dict() for e, edge in self.edges.items()},
            "ports": {port.port_id: port.to_dict() for port in self.ports.values()},
            "robber_hex_id": self.robber_hex_id,
        }