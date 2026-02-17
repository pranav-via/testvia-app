"""Flask web application for Catan."""

import json
from collections import Counter
from typing import Any

from flask import Flask, jsonify, render_template, request

from catan.domain.common import DevCardType, Phase, Resource
from catan.domain.game import Game
from catan.engine.serialization import GameSerializer

# Create Flask app
app = Flask(__name__, template_folder='../../templates', static_folder='../../static')
app.config['SECRET_KEY'] = 'catan-secret-key-change-in-production'

# Store active games (in production, use a database)
active_games: dict[str, Game] = {}


def get_game(game_id: str) -> Game | None:
    """Get active game by ID."""
    return active_games.get(game_id)


@app.route('/')
def index():
    """Render home page."""
    return render_template('index.html')


@app.route('/api/health')
def health():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "version": "0.1.0"})


@app.route('/api/games', methods=['POST'])
def create_game():
    """
    Create a new game.
    Expected body:
    {
        "players": [
            {"name": "Alice", "color": "red"},
            {"name": "Bob", "color": "blue"},
            {"name": "Charlie", "color": "green"}
        ],
        "seed": optional_int
    }
    """
    data = request.get_json()
    if not data or 'players' not in data:
        return jsonify({"error": "Missing players data"}), 400

    players_data = data['players']
    if len(players_data) < 3 or len(players_data) > 4:
        return jsonify({"error": "Catan requires 3-4 players"}), 400

    player_names = [p['name'] for p in players_data]
    colors = [p['color'] for p in players_data]

    # Validate colors are unique
    if len(set(colors)) != len(colors):
        return jsonify({"error": "All players must have unique colors"}), 400

    seed = data.get('seed')

    # Create game
    game = Game(player_names, colors, seed)

    # Store game
    game_id = f"game_{len(active_games)}"
    active_games[game_id] = game

    return jsonify({
        "game_id": game_id,
        "game_state": game.to_dict(include_hidden=False)
    }), 201


@app.route('/api/games/<game_id>', methods=['GET'])
def get_game_state(game_id: str):
    """Get current game state."""
    game = get_game(game_id)
    if not game:
        return jsonify({"error": "Game not found"}), 404

    include_hidden = request.args.get('include_hidden', 'false').lower() == 'true'
    return jsonify({
        "game_id": game_id,
        "game_state": game.to_dict(include_hidden=include_hidden)
    })


@app.route('/api/games/<game_id>/roll', methods=['POST'])
def roll_dice(game_id: str):
    """Roll dice."""
    game = get_game(game_id)
    if not game:
        return jsonify({"error": "Game not found"}), 404

    if game.phase != Phase.MAIN_TURN and game.phase != Phase.ROBBING:
        return jsonify({"error": "Cannot roll in this phase"}), 400

    result = game.roll_dice()

    # Check for winner
    winner = game.check_winner()
    response = {
        "roll": result.roll,
        "robber_active": result.robber_active,
        "payouts": result.payouts,
        "players_to_discard": result.players_to_discard,
        "game_state": game.to_dict(include_hidden=False),
    }
    if winner is not None:
        response["winner"] = winner

    return jsonify(response)


@app.route('/api/games/<game_id>/discard', methods=['POST'])
def discard_resources(game_id: str):
    """Discard resources (when 7 is rolled)."""
    game = get_game(game_id)
    if not game:
        return jsonify({"error": "Game not found"}), 404

    data = request.get_json()
    if not data or 'player_id' not in data or 'resources' not in data:
        return jsonify({"error": "Missing required fields"}), 400

    player_id = data['player_id']
    resources = Counter({Resource(r): int(v) for r, v in data['resources'].items()})

    result = game.discard_resources(player_id, resources)

    if not result.success:
        return jsonify({"error": result.message}), 400

    return jsonify({
        "success": True,
        "message": result.message,
        "game_state": game.to_dict(include_hidden=False),
    })


@app.route('/api/games/<game_id>/robber', methods=['POST'])
def move_robber(game_id: str):
    """Move robber and optionally steal."""
    game = get_game(game_id)
    if not game:
        return jsonify({"error": "Game not found"}), 404

    data = request.get_json()
    if not data or 'hex_id' not in data:
        return jsonify({"error": "Missing hex_id"}), 400

    hex_id = data['hex_id']
    target_player_id = data.get('target_player_id')

    result = game.move_robber(hex_id, target_player_id)

    if not result.success:
        return jsonify({"error": result.message}), 400

    response = {
        "success": True,
        "message": result.message,
        "hex_id": result.hex_id,
        "stolen_from": result.stolen_from,
        "stolen_resource": result.stolen_resource.value if result.stolen_resource else None,
        "game_state": game.to_dict(include_hidden=False),
    }

    # Check for winner after robber
    winner = game.check_winner()
    if winner is not None:
        response["winner"] = winner

    return jsonify(response)


@app.route('/api/games/<game_id>/build/road', methods=['POST'])
def build_road(game_id: str):
    """Build a road."""
    game = get_game(game_id)
    if not game:
        return jsonify({"error": "Game not found"}), 404

    data = request.get_json()
    if not data or 'edge_id' not in data:
        return jsonify({"error": "Missing edge_id"}), 400

    if 'player_id' in data:
        # Verify it's the current player's turn
        if game.current_player_id != data['player_id']:
            return jsonify({"error": "Not your turn"}), 400

    result = game.build_road(data['edge_id'])

    if not result.success:
        return jsonify({"error": result.message}), 400

    return jsonify({
        "success": True,
        "message": result.message,
        "piece_id": result.piece_id,
        "game_state": game.to_dict(include_hidden=False),
    })


@app.route('/api/games/<game_id>/build/settlement', methods=['POST'])
def build_settlement(game_id: str):
    """Build a settlement."""
    game = get_game(game_id)
    if not game:
        return jsonify({"error": "Game not found"}), 404

    data = request.get_json()
    if not data or 'node_id' not in data:
        return jsonify({"error": "Missing node_id"}), 400

    if 'player_id' in data:
        if game.current_player_id != data['player_id']:
            return jsonify({"error": "Not your turn"}), 400

    result = game.build_settlement(data['node_id'])

    if not result.success:
        return jsonify({"error": result.message}), 400

    return jsonify({
        "success": True,
        "message": result.message,
        "piece_id": result.piece_id,
        "game_state": game.to_dict(include_hidden=False),
    })


@app.route('/api/games/<game_id>/build/city', methods=['POST'])
def build_city(game_id: str):
    """Build a city."""
    game = get_game(game_id)
    if not game:
        return jsonify({"error": "Game not found"}), 404

    data = request.get_json()
    if not data or 'node_id' not in data:
        return jsonify({"error": "Missing node_id"}), 400

    if 'player_id' in data:
        if game.current_player_id != data['player_id']:
            return jsonify({"error": "Not your turn"}), 400

    result = game.build_city(data['node_id'])

    if not result.success:
        return jsonify({"error": result.message}), 400

    return jsonify({
        "success": True,
        "message": result.message,
        "piece_id": result.piece_id,
        "game_state": game.to_dict(include_hidden=False),
    })


@app.route('/api/games/<game_id>/buy-dev-card', methods=['POST'])
def buy_dev_card(game_id: str):
    """Buy a development card."""
    game = get_game(game_id)
    if not game:
        return jsonify({"error": "Game not found"}), 404

    result = game.buy_dev_card()

    if not result.success:
        return jsonify({"error": result.message}), 400

    return jsonify({
        "success": True,
        "message": result.message,
        "card_type": result.card_type,
        "cards_remaining": result.cards_remaining,
        "game_state": game.to_dict(include_hidden=False),
    })


@app.route('/api/games/<game_id>/play-dev-card', methods=['POST'])
def play_dev_card(game_id: str):
    """Play a development card."""
    game = get_game(game_id)
    if not game:
        return jsonify({"error": "Game not found"}), 404

    data = request.get_json()
    if not data or 'card_type' not in data:
        return jsonify({"error": "Missing card_type"}), 400

    result = game.play_dev_card(data['card_type'])

    if not result.success:
        return jsonify({"error": result.message}), 400

    return jsonify({
        "success": True,
        "message": result.message,
        "game_state": game.to_dict(include_hidden=False),
    })


@app.route('/api/games/<game_id>/trade', methods=['POST'])
def trade_bank(game_id: str):
    """Trade with the bank."""
    game = get_game(game_id)
    if not game:
        return jsonify({"error": "Game not found"}), 404

    data = request.get_json()
    if not data or 'give' not in data or 'get' not in data:
        return jsonify({"error": "Missing give or get resources"}), 400

    give = Counter({Resource(r): int(v) for r, v in data['give'].items()})
    get_resources = Counter({Resource(r): int(v) for r, v in data['get'].items()})
    port_ratio = data.get('port_ratio', 4)  # Default to 4:1

    result = game.trade_with_bank(give, get_resources, port_ratio)

    if not result.success:
        return jsonify({"error": result.message}), 400

    return jsonify({
        "success": True,
        "message": result.message,
        "player_resources_after": result.player_resources_after,
        "game_state": game.to_dict(include_hidden=False),
    })


@app.route('/api/games/<game_id>/end-turn', methods=['POST'])
def end_turn(game_id: str):
    """End current turn."""
    game = get_game(game_id)
    if not game:
        return jsonify({"error": "Game not found"}), 404

    result = game.end_turn()

    return jsonify({
        "success": result.success,
        "message": result.message,
        "game_state": game.to_dict(include_hidden=False),
    })


@app.route('/api/games/<game_id>/save', methods=['POST'])
def save_game(game_id: str):
    """Save game state."""
    game = get_game(game_id)
    if not game:
        return jsonify({"error": "Game not found"}), 404

    try:
        filepath = f"/tmp/{game_id}.json"
        GameSerializer.save_to_file(game, filepath)
        return jsonify({
            "success": True,
            "message": f"Game saved to {filepath}",
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/victory-points/<game_id>/<int:player_id>', methods=['GET'])
def get_victory_points(game_id: str, player_id: int):
    """Get victory points for a player (including hidden)."""
    game = get_game(game_id)
    if not game:
        return jsonify({"error": "Game not found"}), 404

    if player_id not in game.players:
        return jsonify({"error": "Player not found"}), 404

    points = game.calculate_victory_points(player_id)
    return jsonify({
        "player_id": player_id,
        "victory_points": points,
        "wins_immediately": points >= 10,
    })


def main():
    """Run the Flask app."""
    app.run(host='0.0.0.0', port=5000, debug=True)


if __name__ == '__main__':
    main()