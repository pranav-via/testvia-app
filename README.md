# Settlers of Catan - Web Application

> A full implementation of the classic board game Settlers of Catan as a web application.

This repository provides a complete web-based implementation of Settlers of Catan (base game) using Python and Flask. It features a modern web interface, full game rules implementation, and support for 3-4 players.

## Overview

Settlers of Catan is a classic resource management and trading board game. This implementation brings the game to the web with:

- **Full base game rules**: Resource production, building, trading, development cards, robber mechanics
- **Web interface**: Modern, responsive web UI for hot-seat multiplayer
- **Deterministic gameplay**: Seedable random number generator for reproducible games
- **Complete game flow**: Setup phase (snake draft), main turns, victory point tracking
- **Save/Load**: JSON serialization for saving game states

## Key Features

- **🎲 Complete dice mechanics**: Resource distribution, robber activation on 7s, discard rules
- **🏗️ Building system**: Roads, settlements, and cities with proper validation
- **💰 Trading**: Bank trading (4:1), with port trading support
- **🃏 Development cards**: Knight cards, victory points, and special abilities
- **🏴‍☠️ Robber**: Movement, stealing, blocking resource production
- **🏆 Victory conditions**: Road and city points, longest road, largest army
- **💾 Save/Load**: Serialize game state to JSON files
- **🧪 Comprehensive testing**: Unit tests for all core mechanics

## Requirements

- **Python**: 3.12 or higher
- **pip**: Python package manager
- **Docker** (optional, for containerized deployment)

## Getting Started

### Installation

```bash
# Clone the repository
git clone <repo-url>
cd catan

# Install dependencies
pip install -e ".[dev]"
```

### Running the Application

```bash
# Run the Flask web server
python -m catan.app

# The application will be available at http://localhost:5000
```

### Using Docker (Recommended)

```bash
# Build and run with Docker Compose
docker-compose up --build

# The application will be available at http://localhost:5000

# Or run the container manually
docker build -t catan .
docker run -p 5000:5000 catan
```

### Testing

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_setup_phase.py

# Run tests with coverage
pytest --cov=src/catan --cov-report=html

# Run tests with verbose output
pytest -v
```

## Repository Structure

```
.
├── README.md                      # This file
├── CONTRIBUTING.md                # Contribution guidelines
├── LICENSE                        # MIT License
├── CHANGELOG.md                   # Changelog of changes
├── Dockerfile                     # Docker configuration
├── docker-compose.yml             # Docker Compose configuration
├── pyproject.toml                 # Python project configuration
├── src/
│   └── catan/
│       ├── __init__.py            # Package initialization
│       ├── app.py                 # Flask web application
│       ├── domain/
│       │   ├── common.py          # Enums and constants
│       │   ├── game.py            # Game orchestration
│       │   ├── board.py           # Board representation
│       │   ├── pieces.py          # Roads, settlements, cities
│       │   ├── cards.py           # Development cards and bank
│       │   ├── player.py          # Player state management
│       │   ├── actions.py         # Action definitions
│       │   └── rules.py           # Rule validation
│       └── engine/
│           ├── randomness.py      # Seedable RNG
│           └── serialization.py   # Save/Load functionality
├── templates/
│   └── index.html                 # Main web interface
├── static/
│   ├── css/style.css              # Application styles
│   └── js/app.js                  # Client-side JavaScript
└── tests/
    ├── test_setup_phase.py        # Setup phase tests
    ├── test_dice_distribution.py  # Dice roll tests
    ├── test_build_rules.py        # Building validation tests
    └── test_robber.py             # Robber mechanics tests
```

## Game Mechanics Implementation

### Setup Phase
- Snake draft placement for initial settlements and roads
- Reverse order for second placement round
- Initial resource grants from placed settlement's adjacent hexes
- Distance rule enforcement (settlements must be 2+ edges apart)

### Resource Production
- Dice roll distribution (2-12, excluding 7)
- Production blocked by robber
- Cities produce 2x resources
- Desert produces nothing

### Building Rules
- **Road**: Costs 1 wood + 1 brick, must connect to player's network
- **Settlement**: Costs 1 wood + 1 brick + 1 sheep + 1 wheat, distance rule applies
- **City**: Costs 2 wheat + 3 ore, must upgrade existing settlement

### Trading
- Bank trading at 4:1 ratio
- Port trading support (2:1 specific, 3:1 generic)

### Robber Mechanics
- Activated on roll of 7
- Players with >7 cards must discard half (rounded down)
- Robber blocks resource production on hex
- Current player steals random resource from adjacent player

### Development Cards
- Knight cards: Move robber, count toward largest army
- Victory Point cards: Hidden until game end
- Road Building, Monopoly, Year of Plenty (basic support)

### Victory Conditions
- First player to reach 10 victory points wins
- Points from:
  - Settlements (1 VP each)
  - Cities (2 VP each)
  - Development cards (1 VP each)
  - Longest Road (2 VP bonus)
  - Largest Army (2 VP bonus)

## API Endpoints

- `POST /api/games` - Create a new game
- `GET /api/games/{game_id}` - Get game state
- `POST /api/games/{game_id}/roll` - Roll dice
- `POST /api/games/{game_id}/robber` - Move robber
- `POST /api/games/{game_id}/build/road` - Build road
- `POST /api/games/{game_id}/build/settlement` - Build settlement
- `POST /api/games/{game_id}/build/city` - Build city
- `POST /api/games/{game_id}/buy-dev-card` - Buy development card
- `POST /api/games/{game_id}/trade` - Trade with bank
- `POST /api/games/{game_id}/end-turn` - End current turn
- `POST /api/games/{game_id}/save` - Save game state
- `GET /api/victory-points/{game_id}/{player_id}` - Get player's VP

## Contributing

Contributions are welcome! Please read our contributing guidelines before submitting pull requests.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

**Important**: When making PRs that change functionality, ensure:
- All tests pass: `pytest`
- Code is formatted: `ruff check src/`
- Type hints are added where appropriate

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

This is an implementation of the board game [Settlers of Catan](https://www.catan.com/) by Klaus Teuber. This is a fan project for educational purposes and is not affiliated with or endorsed by Catan GmbH.

---

*Built with ❤️ using Python and Flask*