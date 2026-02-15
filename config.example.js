// ===================================
// Flight Tracker Configuration
// ===================================

// Replace this file with config.js for local development
// DO NOT commit config.js to version control

const CONFIG = {
    // API Configuration
    // Set USE_MOCK_DATA to false to use real API
    USE_MOCK_DATA: true,

    // Flight API Provider Settings
    // AviationStack (Free tier: 500 requests/month)
    // Sign up at: https://aviationstack.com/
    AVIATIONSTACK: {
        BASE_URL: 'http://api.aviationstack.com/v1',
        API_KEY: 'YOUR_API_KEY_HERE', // Get free key from aviationstack.com
    },

    // Alternative: OpenSky Network (Free, limited data)
    // No API key required, but limited to current flights only
    OPENSKY: {
        BASE_URL: 'https://opensky-network.org/api'
    },

    // Polling Configuration (for live updates)
    POLLING_INTERVAL: 60000, // Refresh saved flights every 60 seconds (ms)

    // Local Storage Keys
    STORAGE_KEYS: {
        SAVED_FLIGHTS: 'triptracker_saved_flights',
        LAST_UPDATED: 'triptracker_last_updated'
    }
};

// For production, you may want to proxy requests through a backend
// to avoid exposing API keys in client-side code