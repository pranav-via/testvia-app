// Settlers of Catan - Client-Side Application

class CatanGame {
    constructor() {
        this.gameId = null;
        this.gameState = null;
        this.selectedHex = null;
        this.selectedNode = null;
        this.selectedEdge = null;
        this.buildMode = null;

        this.initEventListeners();
    }

    initEventListeners() {
        // Setup section
        document.getElementById('toggle-player-4').addEventListener('click', () => {
            const player4Div = document.getElementById('player-3');
            const btn = document.getElementById('toggle-player-4');
            if (player4Div.style.display === 'none') {
                player4Div.style.display = 'flex';
                btn.textContent = 'Remove 4th Player';
            } else {
                player4Div.style.display = 'none';
                btn.textContent = 'Add 4th Player';
            }
        });

        document.getElementById('start-game').addEventListener('click', () => this.startGame());

        // Game actions
        document.getElementById('btn-roll').addEventListener('click', () => this.rollDice());
        document.getElementById('btn-end-turn').addEventListener('click', () => this.endTurn());
        document.getElementById('btn-buy-dev').addEventListener('click', () => this.buyDevCard());
        document.getElementById('btn-trade').addEventListener('click', () => this.tradeWithBank());

        // Build buttons
        document.querySelectorAll('.build-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const piece = btn.dataset.piece;
                this.setBuildMode(piece);
            });
        });
    }

    async startGame() {
        const players = [];
        const playerInputs = document.querySelectorAll('.player-input');

        playerInputs.forEach(input => {
            if (input.style.display !== 'none') {
                const name = input.querySelector('.player-name').value || `Player ${players.length + 1}`;
                const color = input.querySelector('.player-color').value;
                players.push({ name, color });
            }
        });

        if (players.length < 3) {
            this.logMessage('Need at least 3 players!', 'error');
            return;
        }

        const seed = document.getElementById('seed-input').value || null;

        try {
            const response = await fetch('/api/games', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ players, seed }),
            });

            const data = await response.json();

            if (response.ok) {
                this.gameId = data.game_id;
                this.gameState = data.game_state;

                document.getElementById('setup-section').style.display = 'none';
                document.getElementById('game-section').style.display = 'block';
                document.getElementById('game-id-display').textContent = this.gameId;

                this.updateUI();
                this.logMessage('Game started!', 'success');
            } else {
                this.logMessage(data.error, 'error');
            }
        } catch (error) {
            this.logMessage('Failed to create game: ' + error.message, 'error');
        }
    }

    async fetchGameState() {
        try {
            const response = await fetch(`/api/games/${this.gameId}`);
            const data = await response.json();

            if (response.ok) {
                this.gameState = data.game_state;
                this.updateUI();
            } else {
                this.logMessage(data.error, 'error');
            }
        } catch (error) {
            this.logMessage('Failed to fetch game state', 'error');
        }
    }

    async rollDice() {
        try {
            const response = await fetch(`/api/games/${this.gameId}/roll`, {
                method: 'POST',
            });

            const data = await response.json();

            if (response.ok) {
                this.logMessage(`Rolled ${data.roll}!`, 'success');
                if (data.robber_active) {
                    this.logMessage('Robber activated! Discard if you have >7 cards.', 'info');
                }
                if (data.payouts) {
                    this.formatPayouts(data.payouts);
                }
                if (data.winner !== undefined) {
                    this.logMessage(`🎉 PLAYER ${data.winner} WINS! 🎉`, 'success');
                }
                this.fetchGameState();
            } else {
                this.logMessage(data.error, 'error');
            }
        } catch (error) {
            this.logMessage('Failed to roll dice', 'error');
        }
    }

    async moveRobber(hexId) {
        const adjacentPlayers = this.getAdjacentPlayersToHex(hexId);
        let targetPlayerId = null;

        if (adjacentPlayers.length > 0) {
            const currentPlayer = this.gameState.current_player_id;
            const steablePlayers = adjacentPlayers.filter(pid => pid !== currentPlayer && this.playerHasResources(pid));

            if (steablePlayers.length > 0) {
                targetPlayerId = steablePlayers[0]; // For simplicity, auto-select first
            }
        }

        try {
            const response = await fetch(`/api/games/${this.gameId}/robber`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ hex_id: hexId, target_player_id: targetPlayerId }),
            });

            const data = await response.json();

            if (response.ok) {
                this.logMessage(data.message, 'success');
                if (data.winner !== undefined) {
                    this.logMessage(`🎉 PLAYER ${data.winner} WINS! 🎉`, 'success');
                }
                this.fetchGameState();
            } else {
                this.logMessage(data.error, 'error');
            }
        } catch (error) {
            this.logMessage('Failed to move robber', 'error');
        }
    }

    async buildPiece(pieceType, pieceId) {
        const endpoint = pieceType === 'road' ? 'road' : pieceType === 'settlement' ? 'settlement' : 'city';

        try {
            const response = await fetch(`/api/games/${this.gameId}/build/${endpoint}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ piece_id: pieceId, player_id: this.gameState.current_player_id }),
            });

            const data = await response.json();

            if (response.ok) {
                this.logMessage(data.message, 'success');
                this.buildMode = null;
                this.fetchGameState();
            } else {
                this.logMessage(data.error, 'error');
            }
        } catch (error) {
            this.logMessage(`Failed to build ${pieceType}`, 'error');
        }
    }

    setBuildMode(piece) {
        this.buildMode = piece;
        this.logMessage(`Click on the board to place a ${piece}`, 'info');
    }

    async buyDevCard() {
        try {
            const response = await fetch(`/api/games/${this.gameId}/buy-dev-card`, {
                method: 'POST',
            });

            const data = await response.json();

            if (response.ok) {
                this.logMessage(data.message, 'success');
                this.fetchGameState();
            } else {
                this.logMessage(data.error, 'error');
            }
        } catch (error) {
            this.logMessage('Failed to buy dev card', 'error');
        }
    }

    async tradeWithBank() {
        const giveResource = document.getElementById('trade-give').value;
        const getTarget = document.getElementById('trade-get').value;

        try {
            const response = await fetch(`/api/games/${this.gameId}/trade`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    give: { [giveResource]: 4 },
                    get: { [getTarget]: 1 },
                    port_ratio: 4
                }),
            });

            const data = await response.json();

            if (response.ok) {
                this.logMessage(data.message, 'success');
                this.fetchGameState();
            } else {
                this.logMessage(data.error, 'error');
            }
        } catch (error) {
            this.logMessage('Failed to trade', 'error');
        }
    }

    async endTurn() {
        try {
            const response = await fetch(`/api/games/${this.gameId}/end-turn`, {
                method: 'POST',
            });

            const data = await response.json();

            if (response.ok) {
                this.logMessage(data.message, 'info');
                this.fetchGameState();
            } else {
                this.logMessage(data.error, 'error');
            }
        } catch (error) {
            this.logMessage('Failed to end turn', 'error');
        }
    }

    updateUI() {
        if (!this.gameState) return;

        // Update phase and current player
        document.getElementById('phase-display').textContent =
            this.gameState.phase.replace('_', ' ').toUpperCase();
        const currentPlayer = this.gameState.players[this.gameState.current_player_id];
        document.getElementById('current-player-display').textContent =
            currentPlayer?.name || 'Unknown';

        // Render board
        this.renderBoard();

        // Render players
        this.renderPlayers();

        // Update robber info
        document.getElementById('robber-location').textContent = this.gameState.board.robber_hex_id || 'Unknown';

        // Update action buttons
        this.updateActionButtons();
    }

    renderBoard() {
        const boardView = document.getElementById('board-view');
        boardView.innerHTML = '';

        const hexes = this.gameState.board.hexes;
        const terrainIcons = {
            forest: '🌲',
            hills: '⛰️',
            pasture: '🐑',
            fields: '🌾',
            mountains: '⛏️',
            desert: '🏜️'
        };

        // Sort hexes by position for proper grid layout
        const sortedHexes = Object.entries(hexes).sort(([a], [b]) => {
            const [qa, ra] = a.split(',').map(Number);
            const [qb, rb] = b.split(',').map(Number);
            return ra - rb || qa - qb;
        });

        sortedHexes.forEach(([hexId, hex]) => {
            const hexTile = document.createElement('div');
            hexTile.className = `hex-tile hex-${hex.terrain}`;
            hexTile.dataset.hexId = hexId;

            const icon = document.createElement('div');
            icon.className = 'terrain-icon';
            icon.textContent = terrainIcons[hex.terrain] || '❓';
            hexTile.appendChild(icon);

            if (hex.number) {
                const token = document.createElement('div');
                token.className = 'number-token ' + (this.isRedNumber(hex.number) ? 'red' : '');
                token.textContent = hex.number;
                hexTile.appendChild(token);
            }

            if (this.gameState.board.robber_hex_id === hexId) {
                const robber = document.createElement('div');
                robber.className = 'robber';
                robber.textContent = '🏴‍☠️';
                hexTile.appendChild(robber);
            }

            hexTile.addEventListener('click', () => this.handleHexClick(hexId));
            boardView.appendChild(hexTile);
        });

        // Add spacer divs for proper hex grid
        const spacers = [
            { col: '1 / span 0', row: 1 },
            { col: '7 / span 0', row: 1 },
            { col: '1 / span 0', row: 5 },
            { col: '7 / span 0', row: 5 },
        ];
    }

    renderPlayers() {
        const playersList = document.getElementById('players-list');
        playersList.innerHTML = '';

        const players = this.gameState.players;
        const currentPlayerId = this.gameState.current_player_id;

        const colorMap = {
            red: '#e74c3c',
            blue: '#3498db',
            green: '#2ecc71',
            orange: '#f39c12'
        };

        Object.entries(players).forEach(([playerId, player]) => {
            const playerCard = document.createElement('div');
            playerCard.className = `player-card ${parseInt(playerId) === currentPlayerId ? 'current-turn' : ''}`;

            playerCard.innerHTML = `
                <div class="player-name">
                    <span>
                        <span class="player-color-indicator" style="background: ${colorMap[player.color] || '#888'}"></span>
                        ${player.name}
                    </span>
                    <span>VP: <span id="vp-${playerId}">-</span></span>
                </div>
                <div class="player-resources">
                    ${this.renderResources(player.resources)}
                </div>
                <div class="player-stats">
                    <span>Roads: ${player.roads_remaining}</span>
                    <span>Settlements: ${player.settlements_remaining}</span>
                    <span>Cities: ${player.cities_remaining}</span>
                    <span>Knights: ${player.knights_played}</span>
                </div>
            `;

            playersList.appendChild(playerCard);
        });

        // Fetch victory points for current player
        this.fetchVictoryPoints(currentPlayerId);
    }

    renderResources(resources) {
        const resourceIcons = {
            wood: '🌲',
            brick: '🧱',
            sheep: '🐑',
            wheat: '🌾',
            ore: '⛏️'
        };

        if (!resources) return '<span class="text-muted">No resources</span>';

        return Object.entries(resources)
            .filter(([_, count]) => count > 0)
            .map(([res, count]) => `
                <span class="resource-badge res-${res}">
                    ${resourceIcons[res]} ${count}
                </span>
            `).join('');
    }

    updateActionButtons() {
        const phase = this.gameState.phase;
        const isMainTurn = phase === 'main_turn';
        const isRobberPhase = phase === 'robbing';

        document.getElementById('btn-roll').disabled = !isMainTurn;
        document.getElementById('btn-end-turn').disabled = phase === 'game_over';

        // Build buttons
        document.querySelectorAll('.build-btn').forEach(btn => {
            btn.disabled = !isMainTurn && !phase.includes('setup');
        });

        // Trade and dev cards
        document.getElementById('btn-buy-dev').disabled = !isMainTurn;
        document.getElementById('btn-trade').disabled = !isMainTurn;
    }

    async fetchVictoryPoints(playerId) {
        try {
            const response = await fetch(`/api/victory-points/${this.gameId}/${playerId}`);
            const data = await response.json();
            const vpElement = document.getElementById(`vp-${playerId}`);
            if (vpElement && data.victory_points !== undefined) {
                vpElement.textContent = data.victory_points;
                if (data.victory_points >= 10) {
                    vpElement.style.color = '#ffd700';
                    vpElement.style.fontWeight = 'bold';
                }
            }
        } catch (error) {
            console.error('Failed to fetch victory points', error);
        }
    }

    handleHexClick(hexId) {
        // If robber phase, move robber
        if (this.gameState.phase === 'robbing') {
            this.moveRobber(hexId);
            return;
        }

        // If build mode, handle selection
        if (this.buildMode) {
            // For MVP, we'll auto-select a valid location
            // In a full implementation, this would show nodes/edges for selection
            this.logMessage(`Hex ${hexId} selected. Building ${this.buildMode} nearby...`, 'info');
            // Auto-select first valid node/edge around this hex
            const locations = this.getBuildLocationsAroundHex(hexId, this.buildMode);
            if (locations.length > 0) {
                this.buildPiece(this.buildMode, locations[0]);
            } else {
                this.logMessage(`Cannot build ${this.buildMode} near this hex`, 'error');
            }
        }
    }

    getBuildLocationsAroundHex(hexId, pieceType) {
        // Simplified: return first valid build location
        if (pieceType === 'road' || pieceType === 'settlement') {
            return [hexId]; // Placeholder - would need to find valid edges/nodes
        }
        return [];
    }

    getAdjacentPlayersToHex(hexId) {
        // Simplified: return empty list
        return [];
    }

    playerHasResources(playerId) {
        const player = this.gameState.players[playerId];
        return player.resources && Object.values(player.resources).some(count => count > 0);
    }

    formatPayouts(payouts) {
        for (const [playerId, resources] of Object.entries(payouts)) {
            const player = this.gameState.players[playerId];
            const resourceStr = Object.entries(resources)
                .map(([res, count]) => `${count} ${res}`)
                .join(', ');
            this.logMessage(`${player.name} received: ${resourceStr}`, 'info');
        }
    }

    logMessage(message, type = 'info') {
        const logMessages = document.getElementById('log-messages');
        const logMsg = document.createElement('div');
        logMsg.className = `log-message ${type}`;
        logMsg.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;
        logMessages.insertBefore(logMsg, logMessages.firstChild);

        // Keep only last 50 messages
        while (logMessages.children.length > 50) {
            logMessages.removeChild(logMessages.lastChild);
        }
    }

    isRedNumber(num) {
        // Numbers 6 and 8 are red (most common rolls)
        return num === 6 || num === 8;
    }
}

// Initialize game when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.catanGame = new CatanGame();
});