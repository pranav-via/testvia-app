"""Game rules and validation logic."""

from collections import Counter
from typing import TYPE_CHECKING

from catan.domain.common import PieceType, Resource

if TYPE_CHECKING:
    from catan.domain.board import Board
    from catan.domain.cards import Bank
    from catan.domain.pieces import Edge, Node
    from catan.domain.player import Player


class RuleChecker:
    """Validates game actions according to Catan rules."""

    @staticmethod
    def can_place_settlement(
        board: "Board",
        player: "Player",
        node_id: str,
        is_setup: bool = False,
        check_distance: bool = True,
    ) -> tuple[bool, str]:
        """
        Check if settlement can be placed at node.
        Returns (success, error_message).
        """
        node = board.get_node(node_id)
        if not node:
            return False, "Node not found"

        if node.has_piece():
            return False, "Node already has a piece"

        # Distance rule: must be at least 2 edges from any other settlement/city
        if check_distance:
            for neighbor_id in node.neighbors + [node_id]:
                curr_node = board.get_node(neighbor_id)
                if curr_node and curr_node.has_piece():
                    return False, "Too close to another settlement/city"

        # Must connect to player's road (except during setup)
        if not is_setup:
            connected = False
            for neighbor_id in node.neighbors:
                edge_nodes = sorted([node_id, neighbor_id])
                edge_key = f"E{edge_nodes[0]}-{edge_nodes[1]}"
                edge = board.get_edge(edge_key)
                if edge and edge.owner == player.player_id:
                    connected = True
                    break
            if not connected:
                return False, "Must be connected to your road network"

        # Check resources
        if not is_setup:
            cost = {Resource.WOOD: 1, Resource.BRICK: 1, Resource.SHEEP: 1, Resource.WHEAT: 1}
            if not player.can_afford(cost):
                return False, "Not enough resources"

            if player.settlements_remaining <= 0:
                return False, "No settlements remaining"

        return True, ""

    @staticmethod
    def can_place_city(
        board: "Board",
        player: "Player",
        node_id: str,
    ) -> tuple[bool, str]:
        """
        Check if city can be placed at node.
        Returns (success, error_message).
        """
        node = board.get_node(node_id)
        if not node:
            return False, "Node not found"

        if not node.can_upgrade_to_city(player.player_id):
            return False, "Must upgrade your own settlement"

        # Check resources
        cost = {Resource.WHEAT: 2, Resource.ORE: 3}
        if not player.can_afford(cost):
            return False, "Not enough resources"

        if player.cities_remaining <= 0:
            return False, "No cities remaining"

        return True, ""

    @staticmethod
    def can_place_road(
        board: "Board",
        player: "Player",
        edge_id: str,
        connected_node_id: str | None = None,  # For setup phase
        is_setup: bool = False,
    ) -> tuple[bool, str]:
        """
        Check if road can be placed on edge.
        Returns (success, error_message).
        """
        edge = board.get_edge(edge_id)
        if not edge:
            return False, "Edge not found"

        if edge.has_road():
            return False, "Edge already has a road"

        # Must connect to player's piece or be connected to another road
        if not is_setup:
            connected_to_player = False

            # Check if connects to player's settlement/city
            node_a = board.get_node(edge.node_a)
            node_b = board.get_node(edge.node_b)

            if (node_a and node_a.owner == player.player_id) or \
               (node_b and node_b.owner == player.player_id):
                connected_to_player = True

            # Check if connects to player's road
            for node_id in [edge.node_a, edge.node_b]:
                node = board.get_node(node_id)
                if node:
                    for neighbor_id in node.neighbors:
                        edge_nodes = sorted([node_id, neighbor_id])
                        edge_key = f"E{edge_nodes[0]}-{edge_nodes[1]}"
                        other_edge = board.get_edge(edge_key)
                        if other_edge and other_edge.owner == player.player_id and other_edge.edge_id != edge_id:
                            connected_to_player = True
                            break
                if connected_to_player:
                    break

            if not connected_to_player:
                return False, "Road must connect to your network"
        else:
            # During setup, road must connect to the just-placed settlement
            if connected_node_id and not edge.connects_to(connected_node_id):
                return False, "Road must connect to your settlement"

        # Check resources
        if not is_setup:
            cost = {Resource.WOOD: 1, Resource.BRICK: 1}
            if not player.can_afford(cost):
                return False, "Not enough resources"

            if player.roads_remaining <= 0:
                return False, "No roads remaining"

        return True, ""

    @staticmethod
    def can_buy_dev_card(player: "Player", bank: "Bank") -> tuple[bool, str]:
        """Check if player can buy a development card."""
        cost = {Resource.SHEEP: 1, Resource.WHEAT: 1, Resource.ORE: 1}
        if not player.can_afford(cost):
            return False, "Not enough resources"

        return True, ""

    @staticmethod
    def can_trade_with_bank(
        player: "Player",
        bank: "Bank",
        give: Counter[Resource],
        get: Counter[Resource],
        port_ratio: int = 4,
    ) -> tuple[bool, str]:
        """
        Check if bank trade is valid.
        port_ratio: 4 for default, 3 for generic port, 2 for specific port
        """
        # Check player has resources to give
        if not player.can_afford(dict(give)):
            return False, "Not enough resources to trade"

        # Check bank has resources to give
        if not bank.can_give(get):
            return False, "Bank doesn't have those resources"

        # Check trade ratio
        total_giving = sum(give.values())
        total_getting = sum(get.values())

        # Must be exactly port_ratio for 1
        if not (total_giving == port_ratio and total_getting == 1):
            return False, f"Invalid trade ratio (must be {port_ratio}:1)"

        # Must be giving same type of resource (standard trade)
        if len(give) != 1:
            return False, "Must give same type of resource"

        return True, ""

    @staticmethod
    def check_longest_road(board: "Board", current_holder: int | None = None) -> dict:
        """Calculate longest road for all players."""
        player_roads: dict[int, set[str]] = {}  # player_id -> set of edge_ids
        player_lengths: dict[int, int] = {}

        # Collect roads by player
        for edge in board.edges.values():
            if edge.owner is not None:
                if edge.owner not in player_roads:
                    player_roads[edge.owner] = set()
                player_roads[edge.owner].add(edge.edge_id)

        # Calculate longest path for each player using DFS
        for player_id, edges in player_roads.items():
            max_length = RuleChecker._calculate_longest_path(board, player_id, edges)
            player_lengths[player_id] = max_length

        # Determine longest road holder
        longest_road = {"holder": None, "length": 0, "players": player_lengths}

        if player_lengths:
            max_length = max(player_lengths.values())
            if max_length >= 5:  # Minimum length to claim
                candidates = [pid for pid, length in player_lengths.items() if length == max_length]
                if len(candidates) == 1:
                    longest_road["holder"] = candidates[0]
                    longest_road["length"] = max_length
                elif current_holder in candidates and player_lengths[current_holder] == max_length:
                    # Tie goes to current holder
                    longest_road["holder"] = current_holder
                    longest_road["length"] = max_length

        return longest_road

    @staticmethod
    def _calculate_longest_path(
        board: "Board",
        player_id: int,
        edge_ids: set[str],
    ) -> int:
        """Calculate longest road path for a player using DFS."""
        if not edge_ids:
            return 0

        # Build adjacency list
        adjacency: dict[str, set[str]] = {}
        for edge_id in edge_ids:
            adjacency[edge_id] = set()
            edge = board.get_edge(edge_id)
            if edge:
                # Find connected edges
                for other_edge_id in edge_ids:
                    if edge_id == other_edge_id:
                        continue
                    other_edge = board.get_edge(other_edge_id)
                    if other_edge:
                        # Check if edges share a node
                        if (edge.node_a == other_edge.node_a or edge.node_a == other_edge.node_b or
                            edge.node_b == other_edge.node_a or edge.node_b == other_edge.node_b):
                            adjacency[edge_id].add(other_edge_id)

        # DFS from each edge
        max_length = 0
        for start_edge in edge_ids:
            visited = set()
            length = RuleChecker._dfs_length(start_edge, adjacency, visited)
            max_length = max(max_length, length)

        return max_length

    @staticmethod
    def _dfs_length(edge_id: str, adjacency: dict[str, set[str]], visited: set[str]) -> int:
        """DFS helper to find longest path."""
        visited.add(edge_id)
        max_child_length = 0

        for neighbor in adjacency.get(edge_id, set()):
            if neighbor not in visited:
                max_child_length = max(max_child_length, RuleChecker._dfs_length(neighbor, adjacency, visited))

        return 1 + max_child_length