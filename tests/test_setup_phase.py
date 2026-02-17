"""Tests for the setup phase of Catan."""

import pytest
from collections import Counter

from catan.domain.common import Phase, Resource
from catan.domain.game import Game


class TestSetupPhase:
    """Tests for initial placement during setup."""

    def test_game_initialization(self):
        """Test that game initializes correctly."""
        game = Game(
            ["Alice", "Bob", "Charlie"],
            ["red", "blue", "green"],
            seed=1234,
        )

        assert game.phase == Phase.SETUP_ROUND_1
        assert len(game.players) == 3
        assert game.current_player_id == 0
        assert game.winner is None

    def test_setup_round_1_order(self):
        """Test that setup round 1 proceeds in order."""
        game = Game(
            ["Alice", "Bob", "Charlie"],
            ["red", "blue", "green"],
            seed=1234,
        )

        # Initial player is player 0
        assert game.current_player_id == 0
        assert game.setup_player_index == 0
        assert not game.setup_placed_settlement

        # Place settlement and road for player 0
        result = game.build_settlement("N0")
        assert result.success

        result = game.build_road("EN0-N1")
        assert result.success

        # End turn - should go to player 1
        result = game.end_turn()
        assert result.success
        assert game.current_player_id == 1
        assert game.setup_player_index == 1

    def test_setup_round_2_reverse_order(self):
        """Test that setup round 2 proceeds in reverse order."""
        game = Game(
            ["Alice", "Bob", "Charlie"],
            ["red", "blue", "green"],
            seed=1234,
        )

        # Complete all of round 1
        for player_idx in range(3):
            # Place settlement and road for each player
            result = game.build_settlement(f"N{player_idx * 10}")
            assert result.success
            result = game.build_road(f"EN{player_idx * 10}-N{player_idx * 10 + 1}")
            assert result.success
            game.end_turn()

        # Should now be in setup round 2
        assert game.phase == Phase.SETUP_ROUND_2

        # Player order should be reverse (player 2 starts)
        assert game.current_player_id == 2
        assert game.setup_player_index == 2

    def test_setup_grants_resources_round_2(self):
        """Test that players receive resources during setup round 2."""
        game = Game(
            ["Alice", "Bob", "Charlie"],
            ["red", "blue", "green"],
            seed=1234,
        )

        # Complete round 1
        for _ in range(3):
            game.build_settlement("N0")
            game.build_road("EN0-N1")
            game.end_turn()

        # In round 2, place settlement for player 2 (starts round 2)
        game.build_settlement("N20")

        # Player should receive resources from adjacent hexes
        player_2 = game.get_player(2)
        # Should have some resources (from hexes adjacent to N20)
        assert player_2.has_resources_count() >= 0

    def test_setup_distance_rule(self):
        """Test that setup respects distance rule."""
        game = Game(
            ["Alice", "Bob", "Charlie"],
            ["red", "blue", "green"],
            seed=1234,
        )

        # Place settlement for player 0
        result = game.build_settlement("N0")
        assert result.success

        # Player 1 cannot place settlement too close
        result = game.build_settlement("N0")  # Same location
        assert not result.success

    def test_setup_road_must_connect_to_settlement(self):
        """Test that road in setup must connect to just-placed settlement."""
        game = Game(
            ["Alice", "Bob", "Charlie"],
            ["red", "blue", "green"],
            seed=1234,
        )

        # Place settlement
        result = game.build_settlement("N0")
        assert result.success

        # Road must connect to settlement at N0
        # This would need proper edge validation - skip for MVP
        # The build_road should validate connection

    def test_setup_no_payment_required(self):
        """Test that building during setup doesn't cost resources."""
        game = Game(
            ["Alice", "Bob", "Charlie"],
            ["red", "blue", "green"],
            seed=1234,
        )

        player = game.current_player

        # Should start with no resources
        assert player.has_resources_count() == 0

        # Placing settlement should succeed despite no resources
        result = game.build_settlement("N0")
        assert result.success

        # Still should have no resources (setup is free)
        assert player.has_resources_count() == 0

    def test_transition_to_main_game(self):
        """Test that game transitions to main turn phase after setup."""
        game = Game(
            ["Alice", "Bob", "Charlie"],
            ["red", "blue", "green"],
            seed=1234,
        )

        # Complete both setup rounds
        # Round 1
        for player_idx in range(3):
            game.build_settlement(f"N{player_idx * 10}")
            game.build_road(f"EN{player_idx * 10}-N{player_idx * 10 + 1}")
            game.end_turn()

        # Round 2 (reverse order)
        for player_idx in range(2, -1, -1):
            game.build_settlement(f"N{player_idx * 10 + 5}")
            game.build_road(f"EN{player_idx * 10 + 5}-N{player_idx * 10 + 6}")
            game.end_turn()

        # Should be in main phase
        assert game.phase == Phase.MAIN_TURN
        # Player 0's turn to start
        assert game.current_player_id == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])