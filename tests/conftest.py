"""Pytest configuration and shared fixtures."""

import pytest
from catan.domain.game import Game


@pytest.fixture
def fresh_game_3_players():
    """Create a fresh game with 3 players."""
    return Game(
        ["Alice", "Bob", "Charlie"],
        ["red", "blue", "green"],
        seed=1234,
    )


@pytest.fixture
def fresh_game_4_players():
    """Create a fresh game with 4 players."""
    return Game(
        ["Alice", "Bob", "Charlie", "Dana"],
        ["red", "blue", "green", "orange"],
        seed=5678,
    )


@pytest.fixture
def game_after_setup(fresh_game_3_players):
    """Create a game after setup phase is complete."""
    game = fresh_game_3_players

    # Round 1 (forward)
    for player_idx in range(3):
        game.build_settlement(f"N{player_idx * 10}")
        game.build_road(f"EN{player_idx * 10}-N{player_idx * 10 + 1}")
        game.end_turn()

    # Round 2 (reverse)
    for player_idx in range(2, -1, -1):
        game.build_settlement(f"N{player_idx * 10 + 5}")
        game.build_road(f"EN{player_idx * 10 + 5}-N{player_idx * 10 + 6}")
        game.end_turn()

    # Should be in main phase
    assert game.phase == "main_turn"
    assert game.current_player_id == 0

    return game


@pytest.fixture
def player_with_resources(game_after_setup):
    """Get player 0 with abundant resources for testing."""
    from catan.domain.common import Resource
    player = game_after_setup.get_player(0)
    player.add_resources({
        Resource.WOOD: 10,
        Resource.BRICK: 10,
        Resource.SHEEP: 10,
        Resource.WHEAT: 10,
        Resource.ORE: 10,
    })
    return player


@pytest.fixture
def game_in_robber_phase(fresh_game_3_players):
    """Create a game in robber phase."""
    from catan.domain.common import Resource
    game = fresh_game_3_players

    # Give players lots of resources
    for player_id, player in game.players.items():
        player.add_resources({Resource.WOOD: 10, Resource.BRICK: 10})

    # Activate robber phase
    game.phase = "robbing"
    game.discard_counts = {0: 10, 1: 10, 2: 10}

    return game