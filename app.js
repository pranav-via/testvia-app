// ===================================
// Trip Tracker - Flight Tracking App
// ===================================

// Configuration with fallback
const CONFIG = window.CONFIG || {
    USE_MOCK_DATA: true,
    POLLING_INTERVAL: 60000,
    STORAGE_KEYS: {
        SAVED_FLIGHTS: 'triptracker_saved_flights',
        LAST_UPDATED: 'triptracker_last_updated'
    }
};

class FlightTrackerApp {
    constructor() {
        this.searchResults = [];
        this.savedFlights = [];
        this.pollingInterval = null;

        this.init();
    }

    async init() {
        this.setupEventListeners();
        await this.loadSavedFlights();
        this.startPolling();
        this.updateLastUpdatedTime();
    }

    setupEventListeners() {
        // Flight search form
        const searchForm = document.getElementById('flight-search-form');
        searchForm.addEventListener('submit', (e) => this.handleSearch(e));

        // Jump navigation toggle
        const jumpBtn = document.getElementById('jump-btn');
        const jumpMenu = document.getElementById('jump-menu');
        jumpBtn.addEventListener('click', () => {
            const isExpanded = jumpBtn.getAttribute('aria-expanded') === 'true';
            jumpBtn.setAttribute('aria-expanded', !isExpanded);
            jumpMenu.classList.toggle('hidden');
        });

        // Close jump menu when clicking a link
        jumpMenu.querySelectorAll('a').forEach(link => {
            link.addEventListener('click', () => {
                jumpBtn.setAttribute('aria-expanded', 'false');
                jumpMenu.classList.add('hidden');
            });
        });

        // Close jump menu when clicking outside
        document.addEventListener('click', (e) => {
            if (!jumpBtn.contains(e.target) && !jumpMenu.contains(e.target)) {
                jumpBtn.setAttribute('aria-expanded', 'false');
                jumpMenu.classList.add('hidden');
            }
        });

        // Modal close button
        document.getElementById('close-modal').addEventListener('click', () => {
            document.getElementById('flight-modal').close();
        });

        // Close modal on backdrop click
        document.getElementById('flight-modal').addEventListener('click', (e) => {
            if (e.target === e.currentTarget) {
                e.target.close();
            }
        });
    }

    // =======================
    // Search Functionality
    // =======================

    async handleSearch(e) {
        e.preventDefault();

        const flightNumber = document.getElementById('flight-number').value.trim().toUpperCase();
        const flightDate = document.getElementById('flight-date').value;
        const searchBtn = document.getElementById('btn-search');
        const errorEl = document.getElementById('search-error');

        // Clear previous error
        errorEl.classList.add('hidden');
        errorEl.textContent = '';

        if (!flightNumber) {
            this.showError(errorEl, 'Please enter a flight number');
            return;
        }

        // Show loading state
        searchBtn.classList.add('loading');
        searchBtn.disabled = true;

        try {
            const results = await this.apiSearchFlights(flightNumber, flightDate);
            this.searchResults = results;
            this.renderSearchResults();

            if (results.length === 0) {
                this.showError(errorEl, `No flights found for "${flightNumber}"`);
            }
        } catch (error) {
            console.error('Search error:', error);
            this.showError(errorEl, 'Failed to search flights. Please try again.');
        } finally {
            searchBtn.classList.remove('loading');
            searchBtn.disabled = false;
        }
    }

    async apiSearchFlights(flightNumber, date) {
        if (CONFIG.USE_MOCK_DATA) {
            // Simulate API delay
            await new Promise(resolve => setTimeout(resolve, 500));

            // Load mock data and filter by flight number
            const response = await fetch('data/mock-flights.json');
            const allFlights = await response.json();

            // Filter flights matching the search
            return allFlights.filter(flight => {
                const matchesNumber = flight.flightNumber.toUpperCase() === flightNumber;
                const matchesDate = !date || flight.scheduledDeparture.startsWith(date);
                return matchesNumber && matchesDate;
            });
        } else {
            // Real API call (AviationStack example)
            // You'll need to implement this based on your chosen API
            console.log('Would call real API for:', flightNumber, date);
            return [];
        }
    }

    // =======================
    // Saved Flights Management
    // =======================

    async loadSavedFlights() {
        try {
            const stored = localStorage.getItem(CONFIG.STORAGE_KEYS.SAVED_FLIGHTS);
            if (stored) {
                const flightIds = JSON.parse(stored);
                await this.fetchSavedFlightsData(flightIds);
            }
        } catch (error) {
            console.error('Error loading saved flights:', error);
            this.savedFlights = [];
        }
        this.renderSavedFlights();
    }

    async fetchSavedFlightsData(flightIds) {
        if (CONFIG.USE_MOCK_DATA) {
            const response = await fetch('data/mock-flights.json');
            const allFlights = await response.json();
            this.savedFlights = allFlights.filter(f => flightIds.includes(f.flightId));
        } else {
            // Fetch from real API
            this.savedFlights = [];
        }
    }

    saveFlight(flightId) {
        const flight = this.searchResults.find(f => f.flightId === flightId);
        if (!flight) return;

        // Check if already saved
        if (this.savedFlights.some(f => f.flightId === flightId)) {
            return;
        }

        this.savedFlights.push(flight);
        this.saveToStorage();
        this.renderSavedFlights();
        this.renderSearchResults(); // Update button states
    }

    removeFlight(flightId) {
        this.savedFlights = this.savedFlights.filter(f => f.flightId !== flightId);
        this.saveToStorage();
        this.renderSavedFlights();
        this.renderSearchResults(); // Update button states
    }

    saveToStorage() {
        const flightIds = this.savedFlights.map(f => f.flightId);
        localStorage.setItem(CONFIG.STORAGE_KEYS.SAVED_FLIGHTS, JSON.stringify(flightIds));
    }

    // =======================
    // Polling for Live Updates
    // =======================

    startPolling() {
        // Refresh saved flights every polling interval
        this.pollingInterval = setInterval(async () => {
            if (this.savedFlights.length > 0) {
                const flightIds = this.savedFlights.map(f => f.flightId);
                await this.fetchSavedFlightsData(flightIds);
                this.renderSavedFlights();
                this.updateLastUpdatedTime();
            }
        }, CONFIG.POLLING_INTERVAL);
    }

    stopPolling() {
        if (this.pollingInterval) {
            clearInterval(this.pollingInterval);
            this.pollingInterval = null;
        }
    }

    updateLastUpdatedTime() {
        const lastUpdatedEl = document.getElementById('last-updated');
        if (lastUpdatedEl && this.savedFlights.length > 0) {
            const now = new Date();
            const timeStr = now.toLocaleTimeString('en-US', {
                hour: '2-digit',
                minute: '2-digit'
            });
            lastUpdatedEl.textContent = `Updated ${timeStr}`;
        } else if (lastUpdatedEl) {
            lastUpdatedEl.textContent = '';
        }
    }

    // =======================
    // Rendering Functions
    // =======================

    renderSearchResults() {
        const container = document.getElementById('results-container');
        const errorEl = document.getElementById('search-error');

        if (this.searchResults.length === 0) {
            container.innerHTML = '<p class="placeholder-message">No flights found. Try a different flight number.</p>';
            return;
        }

        const html = this.searchResults.map(flight => {
            const isSaved = this.savedFlights.some(f => f.flightId === flight.flightId);
            return this.createFlightCard(flight, isSaved, 'search');
        }).join('');

        container.innerHTML = html;

        // Attach event listeners
        this.attachCardEventListeners('search');
    }

    renderSavedFlights() {
        const container = document.getElementById('saved-flights-container');

        if (this.savedFlights.length === 0) {
            container.innerHTML = '<p class="placeholder-message">No saved flights. Search and save flights to track them here.</p>';
            this.updateLastUpdatedTime();
            return;
        }

        // Sort by departure time
        const sorted = [...this.savedFlights].sort((a, b) =>
            new Date(a.scheduledDeparture) - new Date(b.scheduledDeparture)
        );

        const html = sorted.map(flight =>
            this.createFlightCard(flight, true, 'saved')
        ).join('');

        container.innerHTML = html;
        this.attachCardEventListeners('saved');
    }

    createFlightCard(flight, isSaved, context) {
        const statusClass = `status-${flight.status.toLowerCase()}`;
        const depTime = this.formatTime(flight.scheduledDeparture);
        const arrTime = this.formatTime(flight.scheduledArrival);
        const depDate = this.formatDate(flight.scheduledDeparture);

        const saveBtnHTML = context === 'search' ? `
            <button
                class="btn-save"
                data-flight-id="${flight.flightId}"
                aria-label="${isSaved ? 'Flight saved' : `Save ${flight.flightNumber} to your flights`}"
                ${isSaved ? 'disabled' : ''}
            >
                ${isSaved ? '✓ Saved' : '+ Save'}
            </button>
        ` : `
            <button
                class="btn-remove"
                data-flight-id="${flight.flightId}"
                aria-label="Remove ${flight.flightNumber} from your flights"
            >
                Remove
            </button>
        `;

        return `
            <article class="flight-card ${statusClass}" data-flight-id="${flight.flightId}">
                <div class="flight-header">
                    <div class="flight-identifier">
                        <span class="flight-number">${this.escapeHtml(flight.flightNumber)}</span>
                        <span class="flight-airline">${this.escapeHtml(flight.airline)}</span>
                    </div>
                    <span class="status-badge ${statusClass}">${this.formatStatus(flight.status)}</span>
                </div>
                <div class="flight-route">
                    <div class="flight-departure">
                        <div class="airport-code">${this.escapeHtml(flight.origin.code)}</div>
                        <div class="city-name">${this.escapeHtml(flight.origin.city)}</div>
                        <div class="time-label">Dep</div>
                        <div class="time">${depTime}</div>
                    </div>
                    <div class="flight-visual">
                        <div class="flight-icon">✈</div>
                        <div class="flight-line"></div>
                    </div>
                    <div class="flight-arrival">
                        <div class="airport-code">${this.escapeHtml(flight.destination.code)}</div>
                        <div class="city-name">${this.escapeHtml(flight.destination.city)}</div>
                        <div class="time-label">Arr</div>
                        <div class="time">${arrTime}</div>
                    </div>
                </div>
                <div class="flight-meta">
                    <span class="meta-date">${depDate}</span>
                    ${flight.gate.departure ? `<span class="meta-gate">Gate ${this.escapeHtml(flight.gate.departure)}</span>` : ''}
                </div>
                <div class="flight-footer">
                    <button
                        class="btn-details"
                        data-flight-id="${flight.flightId}"
                        aria-label="View details for ${this.escapeHtml(flight.flightNumber)}"
                    >
                        View Details
                    </button>
                    ${saveBtnHTML}
                </div>
            </article>
        `;
    }

    attachCardEventListeners(context) {
        const selector = context === 'search' ? '#results-container' : '#saved-flights-container';
        const container = document.querySelector(selector);

        // Details buttons
        container.querySelectorAll('.btn-details').forEach(btn => {
            btn.addEventListener('click', () => {
                const flightId = btn.dataset.flightId;
                const flight = context === 'search'
                    ? this.searchResults.find(f => f.flightId === flightId)
                    : this.savedFlights.find(f => f.flightId === flightId);
                if (flight) {
                    this.showFlightDetails(flight);
                }
            });
        });

        // Save buttons (search results only)
        container.querySelectorAll('.btn-save').forEach(btn => {
            btn.addEventListener('click', () => {
                const flightId = btn.dataset.flightId;
                this.saveFlight(flightId);
            });
        });

        // Remove buttons (saved flights only)
        container.querySelectorAll('.btn-remove').forEach(btn => {
            btn.addEventListener('click', () => {
                const flightId = btn.dataset.flightId;
                this.removeFlight(flightId);
            });
        });
    }

    showFlightDetails(flight) {
        const modal = document.getElementById('flight-modal');
        const modalTitle = document.getElementById('modal-title');
        const modalBody = document.getElementById('modal-body');

        modalTitle.textContent = `${this.escapeHtml(flight.flightNumber)} - Flight Details`;

        const statusClass = `status-${flight.status.toLowerCase()}`;
        const mapButton = flight.position ? `
            <a
                href="https://www.google.com/maps?q=${flight.position.latitude},${flight.position.longitude}"
                target="_blank"
                rel="noopener noreferrer"
                class="btn-map"
            >
                View on Map
            </a>
        ` : '';

        modalBody.innerHTML = `
            <div class="flight-detail-section">
                <h4>Status</h4>
                <span class="status-badge ${statusClass}">${this.formatStatus(flight.status)}</span>
            </div>

            <div class="flight-detail-grid">
                <div class="detail-block">
                    <h4>Departure</h4>
                    <div class="detail-airport">
                        <span class="detail-code">${this.escapeHtml(flight.origin.code)}</span>
                        <span class="detail-name">${this.escapeHtml(flight.origin.airport)}</span>
                    </div>
                    <div class="detail-time">
                        <label>Scheduled:</label>
                        <time>${this.formatDateTime(flight.scheduledDeparture)}</time>
                    </div>
                    ${flight.estimatedDeparture ? `
                        <div class="detail-time">
                            <label>Estimated:</label>
                            <time>${this.formatDateTime(flight.estimatedDeparture)}</time>
                        </div>
                    ` : ''}
                    ${flight.actualDeparture ? `
                        <div class="detail-time">
                            <label>Actual:</label>
                            <time>${this.formatDateTime(flight.actualDeparture)}</time>
                        </div>
                    ` : ''}
                    ${flight.terminal.departure ? `<div class="detail-info">Terminal: ${this.escapeHtml(flight.terminal.departure)}</div>` : ''}
                    ${flight.gate.departure ? `<div class="detail-info">Gate: ${this.escapeHtml(flight.gate.departure)}</div>` : ''}
                </div>

                <div class="detail-block">
                    <h4>Arrival</h4>
                    <div class="detail-airport">
                        <span class="detail-code">${this.escapeHtml(flight.destination.code)}</span>
                        <span class="detail-name">${this.escapeHtml(flight.destination.airport)}</span>
                    </div>
                    <div class="detail-time">
                        <label>Scheduled:</label>
                        <time>${this.formatDateTime(flight.scheduledArrival)}</time>
                    </div>
                    ${flight.estimatedArrival ? `
                        <div class="detail-time">
                            <label>Estimated:</label>
                            <time>${this.formatDateTime(flight.estimatedArrival)}</time>
                        </div>
                    ` : ''}
                    ${flight.actualArrival ? `
                        <div class="detail-time">
                            <label>Actual:</label>
                            <time>${this.formatDateTime(flight.actualArrival)}</time>
                        </div>
                    ` : ''}
                    ${flight.terminal.arrival ? `<div class="detail-info">Terminal: ${this.escapeHtml(flight.terminal.arrival)}</div>` : ''}
                    ${flight.gate.arrival ? `<div class="detail-info">Gate: ${this.escapeHtml(flight.gate.arrival)}</div>` : ''}
                    ${flight.baggage ? `<div class="detail-info">Baggage: ${this.escapeHtml(flight.baggage)}</div>` : ''}
                </div>
            </div>

            ${flight.aircraft ? `
                <div class="flight-detail-section">
                    <h4>Aircraft</h4>
                    <div class="aircraft-info">
                        <span class="aircraft-type">${this.escapeHtml(flight.aircraft.type)}</span>
                        ${flight.aircraft.registration ? `<span class="aircraft-reg">(${this.escapeHtml(flight.aircraft.registration)})</span>` : ''}
                    </div>
                </div>
            ` : ''}

            <div class="flight-detail-actions">
                ${mapButton}
                <span class="flight-id">${this.escapeHtml(flight.flightId)}</span>
            </div>
        `;

        modal.showModal();
    }

    // =======================
    // Utility Functions
    // =======================

    showError(element, message) {
        element.textContent = message;
        element.classList.remove('hidden');
    }

    formatTime(isoString) {
        try {
            const date = new Date(isoString);
            return date.toLocaleTimeString('en-US', {
                hour: '2-digit',
                minute: '2-digit',
                hour12: true
            });
        } catch {
            return isoString;
        }
    }

    formatDate(isoString) {
        try {
            const date = new Date(isoString);
            return date.toLocaleDateString('en-US', {
                month: 'short',
                day: 'numeric'
            });
        } catch {
            return isoString;
        }
    }

    formatDateTime(isoString) {
        try {
            const date = new Date(isoString);
            return date.toLocaleString('en-US', {
                month: 'short',
                day: 'numeric',
                hour: '2-digit',
                minute: '2-digit',
                hour12: true,
                timeZoneName: 'short'
            });
        } catch {
            return isoString;
        }
    }

    formatStatus(status) {
        const statusMap = {
            'scheduled': 'Scheduled',
            'enroute': 'En Route',
            'landed': 'Landed',
            'delayed': 'Delayed',
            'cancelled': 'Cancelled',
            'ontime': 'On Time',
            'diverted': 'Diverted'
        };
        return statusMap[status.toLowerCase()] || status;
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// Initialize the app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    new FlightTrackerApp();
});