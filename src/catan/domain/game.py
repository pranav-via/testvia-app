"""Main game orchestrator and state machine."""

import copy
from collections import Counter
from typing import TYPE_CHECKING

from catan.domain.actions import (
    ActionResult,
    BuildResult,
    DevCardResult,
    RobberResult,
    RollResult,
    TradeResult,
)
from catan.domain.board import Board
from catan.domain.cards import Bank, Deck
from catan.domain.common import (
    BUILD_COSTS,
    DEV_CARD_COST,
    DISCARD_THRESHOLD,
    LARGEST_ARMY_MIN,
    Phase,
    PieceType,
    VICTORY_POINTS_TO_WIN,
)
from catan.domain.player import Player
from catan.domain.rules import RuleChecker

if TYPE_CHECKING:
    from catan.engine.randomness import RandomGenerator


class Game:
    """Main game state and orchestrator."""

    def __init__(
        self,
        player_names: list[str],
        colors: list[str],
        seed: int | None = None,
    ) -> None:
        """Initialize a new game."""
        if len(player_names) < 3 or len(player_names) > 4:
            raise ValueError("Catan requires 3-4 players")
        if len(player_names) != len(colors):
            raise ValueError("Number of names must match number of colors")

        # Randomness
        from catan.engine.randomness import RandomGenerator
        self.rng: RandomGenerator = RandomGenerator(seed)

        # Game state
        self.board = Board(self.rng)
        self.bank = Bank()
        self.dev_deck = Deck(self.rng)

        # Players
        self.players: dict[int, Player] = {}
        for i, (name, color) in enumerate(zip(player_names, colors)):
            self.players[i] = Player(i, name, color)

        self.turn_order: list[int] = list(range(len(player_names)))
        self.current_turn_index = 0
        self.current_player_id = 0

        # Phase management
        self.phase = Phase.SETUP_ROUND_1
        self.setup_player_index = 0  # Index in turn order for setup
        self.setup_placed_settlement = False  # Track if settlement placed in current setup turn

        # Game state
        self.largest_army_holder: int | None = None
        self.longest_road_holder: int | None = None
        self.winner: int | None = None
        self.pending_discards: dict[int, Counter] = {}  # player_id -> resources to discard
        self.discard_counts: dict[int, int] = {}  # How many each player must discard

        # Actions log (for debugging/undo)
        self.action_log: list[dict] = []

    @property
    def current_player(self) -> Player:
        """Get the current player object."""
        return self.players[self.current_player_id]

    def get_player(self, player_id: int) -> Player | None:
        """Get player by ID."""
        return self.players.get(player_id)

    def roll_dice(self) -> RollResult:
        """Roll dice and distribute resources."""
        roll = self.rng.roll_two_dice()
        result = RollResult(roll=roll, robber_active=roll == 7)

        if roll == 7:
            # Activate robber
            self.phase = Phase.ROBBING
            # Identify players who need to discard
            for player_id, player in self.players.items():
                if player.has_resources_count() > DISCARD_THRESHOLD:
                    discard_amount = player.has_resources_count() // 2
                    result.players_to_discard.append(player_id)
                    self.discard_counts[player_id] = discard_amount
            return result

        # Distribute resources
        for hex_id, hex_obj in self.board.hexes.items():
            if hex_obj.number == roll and hex_obj.hex_id != self.board.robber_hex_id:
                resource = hex_obj.get_resource()
                if resource:
                    # Find all nodes adjacent to this hex
                    node_ids = self.board.get_adjacent_nodes_to_hex(hex_id)
                    for node_id in node_ids:
                        node = self.board.get_node(node_id)
                        if node and node.owner is not None:
                            player = self.players[node.owner]
                            # City gives 2 resources, settlement gives 1
                            amount = 2 if node.has_city() else 1
                            player.add_resources(Counter({resource: amount}))
                            if node.owner not in result.payouts:
                                result.payouts[node.owner] = {}
                            result.payouts[node.owner][resource.value] = \
                                result.payouts[node.owner].get(resource.value, 0) + amount

        self._log_action({
            "type": "roll",
            "roll": roll,
            "player_id": self.current_player_id,
        })
        return result

    def discard_resources(self, player_id: int, resources: Counter) -> ActionResult:
        """Discard resources (when 7 is rolled)."""
        if player_id not in self.discard_counts:
            return ActionResult.failure_result("You don't need to discard")

        player = self.players[player_id]
        discard_amount = self.discard_counts[player_id]

        if sum(resources.values()) != discard_amount:
            return ActionResult.failure_result(
                f"Must discard exactly {discard_amount} resources"
            )

        if not player.can_afford(dict(resources)):
            return ActionResult.failure_result("You don't have those resources")

        player.remove_resources(resources)
        del self.discard_counts[player_id]

        # Check if all discards are done
        if not self.discard_counts:
            # Robber phase continues, waiting for move
            pass

        self._log_action({
            "type": "discard",
            "player_id": player_id,
            "resources": {r.value: v for r, v in resources.items()},
        })

        return ActionResult.success_result("Resources discarded")

    def move_robber(self, hex_id: str, target_player_id: int | None = None) -> RobberResult:
        """Move robber and optionally steal."""
        if not self.board.move_robber(hex_id):
            return RobberResult(
                success=False, message="Invalid hex location", hex_id=hex_id
            )

        stolen_from = None
        stolen_resource = None

        if target_player_id is not None:
            # Steal from target
            if target_player_id == self.current_player_id:
                return RobberResult(
                    success=True, message="Cannot steal from yourself",
                    hex_id=hex_id
                )

            target_player = self.players.get(target_player_id)
            if not target_player:
                return RobberResult(
                    success=True, message="Invalid target player",
                    hex_id=hex_id
                )

            if target_player.has_resources_count() == 0:
                return RobberResult(
                    success=True, message="Target has no resources to steal",
                    hex_id=hex_id
                )

            # Check if target has settlement/city adjacent to robber hex
            adjacent_players = set()
            for node_id in self.board.get_adjacent_nodes_to_hex(hex_id):
                node = self.board.get_node(node_id)
                if node and node.owner is not None:
                    adjacent_players.add(node.owner)

            if target_player_id not in adjacent_players:
                return RobberResult(
                    success=False, message="Target must be adjacent to robber",
                    hex_id=hex_id
                )

            # Steal random resource
            resources = list(target_player.resources.elements())
            if resources:
                stolen_resource = self.rng.choice(resources)
                target_player.remove_resources(Counter({stolen_resource: 1}))
                self.current_player.add_resources(Counter({stolen_resource: 1}))
                stolen_from = target_player_id

        # End robber phase
        if not self.discard_counts:
            if self.phase == Phase.ROBBING:
                self.phase = Phase.MAIN_TURN

        self._log_action({
            "type": "move_robber",
            "player_id": self.current_player_id,
            "hex_id": hex_id,
            "target_player_id": stolen_from,
            "stolen_resource": stolen_resource.value if stolen_resource else None,
        })

        return RobberResult(
            success=True,
            message="Robber moved" + (f" and stole from player {stolen_from}" if stolen_from else ""),
            hex_id=hex_id,
            stolen_from=stolen_from,
            stolen_resource=stolen_resource,
        )

    def build_road(self, edge_id: str) -> BuildResult:
        """Build a road."""
        allowed_phases = [Phase.MAIN_TURN, Phase.SETUP_ROUND_1, Phase.SETUP_ROUND_2]
        if self.phase not in allowed_phases:
            return BuildResult(success=False, message="Cannot build road in this phase")

        is_setup = self.phase in [Phase.SETUP_ROUND_1, Phase.SETUP_ROUND_2]

        can_build, error = RuleChecker.can_place_road(
            self.board, self.current_player, edge_id, is_setup=is_setup,
        )
        if not can_build:
            return BuildResult(success=False, message=error)

        # Pay for road
        if not is_setup:
            cost = BUILD_COSTS[PieceType.ROAD]
            if not self.current_player.pay(cost):
                return BuildResult(success=False, message="Payment failed")

        # Place road
        edge = self.board.get_edge(edge_id)
        if not edge or not edge.place_road(self.current_player_id):
            return BuildResult(success=False, message="Failed to place road")

        self.current_player.use_piece(PieceType.ROAD)

        # Check longest road
        self._update_longest_road()

        self._log_action({
            "type": "build_road",
            "player_id": self.current_player_id,
            "edge_id": edge_id,
        })

        return BuildResult(success=True, message="Road built", piece_type="road", piece_id=edge_id)

    def build_settlement(self, node_id: str) -> BuildResult:
        """Build a settlement."""
        allowed_phases = [Phase.MAIN_TURN, Phase.SETUP_ROUND_1, Phase.SETUP_ROUND_2]
        if self.phase not in allowed_phases:
            return BuildResult(success=False, message="Cannot build settlement in this phase")

        is_setup = self.phase in [Phase.SETUP_ROUND_1, Phase.SETUP_ROUND_2]

        can_build, error = RuleChecker.can_place_settlement(
            self.board, self.current_player, node_id, is_setup=is_setup,
        )
        if not can_build:
            return BuildResult(success=False, message=error)

        # Check distance rule always (except we skip for setup round 2 reverse order)
        check_distance = not (self.phase == Phase.SETUP_ROUND_2 and self.setup_placed_settlement)

        # Pay for settlement
        if not is_setup:
            cost = BUILD_COSTS[PieceType.SETTLEMENT]
            if not self.current_player.pay(cost):
                return BuildResult(success=False, message="Payment failed")

        # Place settlement
        node = self.board.get_node(node_id)
        if not node or not node.place_settlement(self.current_player_id):
            return BuildResult(success=False, message="Failed to place settlement")

        self.current_player.use_piece(PieceType.SETTLEMENT)

        if is_setup:
            self.setup_placed_settlement = True
            # Give initial resources for setup round 2
            if self.phase == Phase.SETUP_ROUND_2:
                self._grant_setup_resources(node_id)

        self._log_action({
            "type": "build_settlement",
            "player_id": self.current_player_id,
            "node_id": node_id,
        })

        return BuildResult(success=True, message="Settlement built", piece_type="settlement", piece_id=node_id)

    def build_city(self, node_id: str) -> BuildResult:
        """Build a city."""
        if self.phase != Phase.MAIN_TURN:
            return BuildResult(success=False, message="Cannot build city in this phase")

        can_build, error = RuleChecker.can_place_city(
            self.board, self.current_player, node_id,
        )
        if not can_build:
            return BuildResult(success=False, message=error)

        # Pay for city
        cost = BUILD_COSTS[PieceType.CITY]
        if not self.current_player.pay(cost):
            return BuildResult(success=False, message="Payment failed")

        # Upgrade to city
        node = self.board.get_node(node_id)
        if not node or not node.upgrade_to_city(self.current_player_id):
            return BuildResult(success=False, message="Failed to upgrade to city")

        self.current_player.use_piece(PieceType.CITY)

        self._log_action({
            "type": "build_city",
            "player_id": self.current_player_id,
            "node_id": node_id,
        })

        return BuildResult(success=True, message="City built", piece_type="city", piece_id=node_id)

    def buy_dev_card(self) -> DevCardResult:
        """Buy a development card."""
        if self.phase != Phase.MAIN_TURN:
            return DevCardResult(success=False, message="Cannot buy dev card in this phase")

        can_buy, error = RuleChecker.can_buy_dev_card(self.current_player, self.bank)
        if not can_buy:
            return DevCardResult(success=False, message=error)

        # Pay for card
        if not self.current_player.pay(DEV_CARD_COST):
            return DevCardResult(success=False, message="Payment failed")

        # Draw card
        card = self.dev_deck.draw()
        if not card:
            return DevCardResult(success=False, message="No dev cards remaining")

        self.current_player.draw_dev_card(card)

        self._log_action({
            "type": "buy_dev_card",
            "player_id": self.current_player_id,
            "card_type": card.value,
        })

        return DevCardResult(
            success=True,
            message=f" Bought {card.value} card",
            card_type=card.value,
            cards_remaining=self.dev_deck.size(),
        )

    def play_dev_card(self, card_type: str) -> DevCardResult:
        """Play a development card."""
        if self.phase != Phase.MAIN_TURN:
            return DevCardResult(success=False, message="Cannot play dev card in this phase")

        from catan.domain.common import DevCardType
        try:
            card_enum = DevCardType(card_type)
        except ValueError:
            return DevCardResult(success=False, message="Invalid card type")

        if not self.current_player.play_dev_card(card_enum):
            return DevCardResult(success=False, message="Cannot play that card")

        # Handle card effects
        if card_enum == DevCardType.KNIGHT:
            # Knight allows moving robber
            self.phase = Phase.ROBBING
            # Update largest army
            self._update_largest_army()

        # Victory point cards are hidden until end
        # TODO: Implement other dev card effects

        self._log_action({
            "type": "play_dev_card",
            "player_id": self.current_player_id,
            "card_type": card_type,
        })

        return DevCardResult(
            success=True,
            message=f"Played {card_type} card",
            card_type=card_type,
            cards_remaining=self.dev_deck.size(),
        )

    def trade_with_bank(
        self,
        give: Counter,
        get: Counter,
        port_ratio: int = 4,
    ) -> TradeResult:
        """Trade resources with the bank."""
        if self.phase != Phase.MAIN_TURN:
            return TradeResult(
                success=False,
                message="Cannot trade in this phase",
                player_resources_after={r.value: v for r, v in self.current_player.resources.items()},
            )

        # Validate trade
        can_trade, error = RuleChecker.can_trade_with_bank(
            self.current_player, self.bank, give, get, port_ratio
        )
        if not can_trade:
            return TradeResult(
                success=False,
                message=error,
                player_resources_after={r.value: v for r, v in self.current_player.resources.items()},
            )

        # Execute trade
        self.current_player.remove_resources(give)
        self.current_player.add_resources(get)

        self.bank.take(give)
        self.bank.give(get)

        self._log_action({
            "type": "trade_bank",
            "player_id": self.current_player_id,
            "give": {r.value: v for r, v in give.items()},
            "get": {r.value: v for r, v in get.items()},
            "ratio": port_ratio,
        })

        return TradeResult(
            success=True,
            message="Trade completed",
            player_resources_after={r.value: v for r, v in self.current_player.resources.items()},
        )

    def end_turn(self) -> ActionResult:
        """End current player's turn."""
        if self.phase == Phase.GAME_OVER:
            return ActionResult.failure_result("Game is over")

        # Handle setup phases
        if self.phase == Phase.SETUP_ROUND_1:
            self.setup_player_index += 1
            if self.setup_player_index >= len(self.players):
                # Start setup round 2 (reverse order)
                self.phase = Phase.SETUP_ROUND_2
                self.setup_player_index = len(self.players) - 1
            self.current_turn_index = self.setup_player_index
            self.current_player_id = self.turn_order[self.current_turn_index]
            self.setup_placed_settlement = False

        elif self.phase == Phase.SETUP_ROUND_2:
            self.setup_player_index -= 1
            if self.setup_player_index < 0:
                # Setup complete, start main game
                self.phase = Phase.MAIN_TURN
                self.current_turn_index = 0
                self.current_player_id = self.turn_order[0]
            else:
                self.current_turn_index = self.setup_player_index
                self.current_player_id = self.turn_order[self.current_turn_index]
            self.setup_placed_settlement = False

        else:
            # Main turn progression
            self.current_turn_index = (self.current_turn_index + 1) % len(self.players)
            self.current_player_id = self.turn_order[self.current_turn_index]

        # Start new player's turn
        self.current_player.start_turn()

        self._log_action({
            "type": "end_turn",
            "player_id": self.turn_order[(self.current_turn_index - 1) % len(self.players)],
            "next_player_id": self.current_player_id,
        })

        return ActionResult.success_result(f"Turn ended. {self.current_player.name}'s turn.")

    def calculate_victory_points(self, player_id: int) -> int:
        """Calculate total victory points for a player."""
        player = self.players[player_id]
        points = 0

        # Points from settlements and cities
        for node in self.board.nodes.values():
            if node.owner == player_id:
                points += node.get_victory_points()

        # Points from development cards (victory point cards)
        for card in player.dev_cards:
            if card == "victory_point":
                points += 1

        # Points from longest road
        if self.longest_road_holder == player_id:
            points += 2

        # Points from largest army
        if self.largest_army_holder == player_id:
            points += 2

        return points

    def check_winner(self) -> int | None:
        """Check if any player has won."""
        for player_id in self.players:
            if self.calculate_victory_points(player_id) >= VICTORY_POINTS_TO_WIN:
                self.winner = player_id
                self.phase = Phase.GAME_OVER
                return player_id
        return None

    def _grant_setup_resources(self, node_id: str) -> None:
        """Grant resources to player from hexes adjacent to settlement."""
        player = self.current_player
        for hex_id, hex_obj in self.board.hexes.items():
            if hex_obj.terrain != "desert":
                resource = hex_obj.get_resource()
                if resource:
                    adjacent_nodes = self.board.get_adjacent_nodes_to_hex(hex_id)
                    if node_id in adjacent_nodes:
                        player.add_resources({resource: 1})

    def _update_longest_road(self) -> None:
        """Update longest road holder."""
        result = RuleChecker.check_longest_road(self.board, self.longest_road_holder)
        self.longest_road_holder = result["holder"]

    def _update_largest_army(self) -> None:
        """Update largest army holder."""
        # Find player with most knights (min 3)
        max_knights = 0
        leader = self.largest_army_holder

        for player_id, player in self.players.items():
            if player.knights_played >= LARGEST_ARMY_MIN:
                if player.knights_played > max_knights:
                    max_knights = player.knights_played
                    leader = player_id
                elif player.knights_played == max_knights:
                    # Tie - current holder keeps it
                    if leader != player_id:
                        leader = leader

        self.largest_army_holder = leader

    def _log_action(self, action: dict) -> None:
        """Log an action for debugging."""
        self.action_log.append(action)

    def to_dict(self, include_hidden: bool = False) -> dict:
        """Return game state as dict."""
        return {
            "players": {pid: p.to_dict(include_hidden) for pid, p in self.players.items()},
            "board": self.board.to_dict(),
            "bank": self.bank.to_dict(),
            "dev_deck_remaining": self.dev_deck.size(),
            "turn_order": self.turn_order,
            "current_turn_index": self.current_turn_index,
            "current_player_id": self.current_player_id,
            "phase": self.phase.value,
            "largest_army_holder": self.largest_army_holder,
            "longest_road_holder": self.longest_road_holder,
            "winner": self.winner,
            "seed": self.rng.get_seed(),
        }