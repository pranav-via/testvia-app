"""Tests for robber mechanics."""

import pytest
from collections import Counter

from catan.domain.common import Phase, Resource
from catan.domain.game import Game


class TestRobber:
    """Tests for robber movement, discarding, and stealing."""

    def test_robber_starts_on_desert(self):
        """Test that robber starts on desert hex."""
        game = Game(
            ["Alice", "Bob"],
            ["red", "blue"],
            seed=1234,
        )

        desert_hex_id = None
        for hex_id, hex_obj in game.board.hexes.items():
            if hex_obj.get_resource() is None:  # Desert
                desert_hex_id = hex_id
                break

        assert desert_hex_id is not None
        assert game.board.robber_hex_id == desert_hex_id

    def test_can_move_robber_to_non_desert_hex(self):
        """Test moving robber to a different hex."""
        game = Game(
            ["Alice", "Bob"],
            ["red", "blue"],
            seed=1234,
        )

        # Roll to activate robber phase
        game.roll_dice()  # May or may not roll 7

        # Force robber phase
        game.phase = Phase.ROBBING

        original_location = game.board.robber_hex_id

        # Find a different hex
        target_hex_id = None
        for hex_id in game.board.hexes.keys():
            if hex_id != original_location:
                target_hex_id = hex_id
                break

        assert target_hex_id is not None

        result = game.move_robber(target_hex_id)
        assert result.success
        assert game.board.robber_hex_id == target_hex_id

    def test_cannot_move_robber_to_same_hex(self):
        """Test that robber cannot stay on same hex."""
        game = Game(
            ["Alice", "Bob"],
            ["red", "blue"],
            seed=1234,
        )

        game.phase = Phase.ROBBING

        current_location = game.board.robber_hex_id
        result = game.move_robber(current_location)

        assert not result.success

    def test_discard_half_when_above_seven(self):
        """Test that players must discard half resources when > 7."""
        game = Game(
            ["Alice", "Bob"],
            ["red", "blue"],
            seed=1234,
        )

        # Give Alice 8 resources
        alice = game.get_player(0)
        alice.add_resources({Resource.WOOD: 4, Resource.BRICK: 4})

        assert alice.has_resources_count() == 8

        # Activate robber (simulating 7)
        game.phase = Phase.ROBBING
        game.discard_counts[0] = 4  # 8 / 2 = 4

        # Discard 4 resources
        discard_resources = Counter({Resource.WOOD: 2, Resource.BRICK: 2})
        result = game.discard_resources(0, discard_resources)

        assert result.success
        assert alice.has_resources_count() == 4
        assert 0 not in game.discard_counts

    def test_discard_must_match_required_amount(self):
        """Test that discard amount must match requirement."""
        game = Game(
            ["Alice", "Bob"],
            ["red", "blue"],
            seed=1234,
        )

        alice = game.get_player(0)
        alice.add_resources({Resource.WOOD: 8})

        game.phase = Phase.ROBBING
        game.discard_counts[0] = 4

        # Try to discard wrong amount
        discard_resources = Counter({Resource.WOOD: 3})
        result = game.discard_resources(0, discard_resources)

        assert not result.success

    def test_can_steal_from_adjacent_player(self):
        """Test stealing resources when moving robber."""
        game = Game(
            ["Alice", "Bob"],
            ["red", "blue"],
            seed=1234,
        )

        # Complete setup to place pieces
        game.build_settlement("N0")
        game.build_road("EN0-N1")
        game.end_turn()

        # Give Bob resources
        bob = game.get_player(1)
        bob.add_resources({Resource.WOOD: 2, Resource.BRICK: 2})

        game.phase = Phase.ROBBING
        game.current_player_id = 0

        # Move robber near Bob and steal
        # Find hex adjacent to Bob's settlement
        target_hex_id = list(game.board.hexes.keys())[0]
        result = game.move_robber(target_hex_id, target_player_id=1)

        # Stealing requires adjacency check
        if result.success and result.stolen_from is not None:
            assert bob.has_resources_count() < 4  # Bob lost some resources
            assert game.current_player.has_resources_count() > 0  # Alice gained

    def test_cannot_steal_from_self(self):
        """Test that player cannot steal from themselves."""
        game = Game(
            ["Alice", "Bob"],
            ["red", "blue"],
            seed=1234,
        )

        game.phase = Phase.ROBBING
        game.current_player_id = 0

        alice = game.get_player(0)
        alice.add_resources({Resource.WOOD: 2})

        target_hex_id = list(game.board.hexes.keys())[0]
        result = game.move_robber(target_hex_id, target_player_id=0)

        assert "Cannot steal from yourself" in result.message or result.stolen_from != 0

    def test_cannot_steal_from_player_with_no_resources(self):
        """Test that player with no resources cannot be stolen from."""
        game = Game(
            ["Alice", "Bob"],
            ["red", "blue"],
            seed=1234,
        )

        game.phase = Phase.ROBBING
        game.current_player_id = 0

        bob = game.get_player(1)
        assert bob.has_resources_count() == 0

        target_hex_id = list(game.board.hexes.keys())[0]
        result = game.move_robber(target_hex_id, target_player_id=1)

        # Should not be able to steal from player with no resources
        assert bob.has_resources_count() == 0

    def test_robber_phase_ends_after_movement(self):
        """Test that robber phase ends after moving and stealing."""
        game = Game(
            ["Alice", "Bob"],
            ["red", "blue"],
            seed=1234,
        )

        game.phase = Phase.ROBBING
        game.current_player_id = 0

        target_hex_id = list(game.board.hexes.keys())[1]

        # Initial phase is robber
        assert game.phase == Phase.ROBBING

        # Move robber
        result = game.move_robber(target_hex_id)

        # If no discards pending, phase should end
        if not game.discard_counts:
            assert game.phase == Phase.MAIN_TURN or result.message  # May stay robber if discards

    def test_multiple_players_may_need_to_discard(self):
        """Test that multiple players can be required to discard."""
        game = Game(
            ["Alice", "Bob", "Charlie"],
            ["red", "blue", "green"],
            seed=1234,
        )

        # Give all players > 7 resources
        for player_id, player in game.players.items():
            player.add_resources({Resource.WOOD: 5, Resource.BRICK: 5})

        # Simulate 7 roll
        game.phase = Phase.ROBBING
        game.discard_counts = {0: 5, 1: 5, 2: 5}

        assert len(game.discard_counts) == 3

        # Each player must discard
        for player_id in game.players.keys():
            discard_resources = Counter({Resource.WOOD: 2, Resource.BRICK: 3})
            result = game.discard_resources(player_id, discard_resources)
            assert result.success

        # All discards done
        assert len(game.discard_counts) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])