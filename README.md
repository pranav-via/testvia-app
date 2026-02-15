# Trip Tracker - Flight Tracking App

A simple, responsive flight tracking application that allows you to search flights, save them to your personal dashboard, and get live status updates.

## Features

- **Flight Search**: Search flights by flight number (e.g., AA100, UA265, BA178)
- **Save Flights**: Save flights to your personal "My Flights" dashboard for quick access
- **Live Updates**: Automatic status refresh every 60 seconds for saved flights
- **Detailed Information**: View departure/arrival times, terminals, gates, aircraft info, and status
- **Status Badges**: Color-coded status indicators (On Time, Delayed, Cancelled, En Route, Landed)
- **Responsive Design**: Mobile-friendly layout that works on all screen sizes
- **Local Storage**: Your saved flights persist between browser sessions
- **No Build Required**: Simple HTML/CSS/JS - just open and run

## Project Structure

```
.
├── index.html              # Main page structure
├── styles.css              # Styling and responsive design
├── app.js                  # Flight tracking logic
├── config.js               # Local configuration (gitignored)
├── config.example.js       # Example configuration file
├── data/
│   └── mock-flights.json   # Sample flight data for demo
├── README.md               # This file
└── .gitignore              # Git ignore rules
```

## Running Locally

### Option 1: Direct File Open
Simply open `index.html` in your web browser. No server required.

### Option 2: Python Simple Server
```bash
python -m http.server 8000
```
Then visit http://localhost:8000

### Option 3: Node.js HTTP Server
```bash
npx http-server
```

### Option 4: PHP Built-in Server
```bash
php -S localhost:8000
```

## How to Use

### Searching for Flights

1. Enter a flight number in the search field (e.g., "AA100", "UA265", "DL1234")
2. Optionally select a date to filter results
3. Click "Search" to find flights
4. Results will display matching flights with their current status

### Saving Flights

1. Search for a flight
2. Click the "+ Save" button on the flight card
3. The flight will appear in the "My Flights" panel
4. Saved flights are stored in your browser's local storage

### Viewing Flight Details

1. Click "View Details" on any flight card
2. A modal will open with comprehensive information:
   - Departure and arrival airports
   - Scheduled, estimated, and actual times
   - Terminal and gate information
   - Aircraft type and registration
   - Link to view aircraft position on map (if available)

### Live Updates

- Saved flights automatically refresh every 60 seconds
- The "Updated" timestamp shows when data was last refreshed
- Status changes will appear automatically

## Mock Data

The app comes with mock flight data for demonstration purposes. The following sample flights are included:

- AA100: New York (JFK) → Los Angeles (LAX)
- UA265: San Francisco (SFO) → Chicago (ORD)
- DL1234: Atlanta (ATL) → Miami (MIA)
- SW2007: Denver (DEN) → Phoenix (PHX)
- BA178: London (LHR) → New York (JFK)
- FJ810: Nadi (NAN) → Sydney (SYD)

## Configuring Real Flight Data API

By default, the app uses mock data. To use a real flight API:

1. Copy `config.example.js` to `config.js` (it's already gitignored)
2. Set `USE_MOCK_DATA: false` in your config
3. Add your API credentials
4. Update `app.js` to integrate with your chosen API

### Supported Flight Data Providers

**AviationStack** (Recommended)
- Free tier: 500 requests/month
- Sign up at: https://aviationstack.com/
- Good global coverage
- RESTful API

**OpenSky Network**
- Completely free
- Limited to current flights only
- No API key required
- Website: https://opensky-network.org/

**AeroDataBox**
- Free tier: 500 calls/day
- Good for real-time tracking
- Website: https://aerodatabox.p.rapidapi.com/

**FlightAware**
- Paid only (no free tier)
- Most comprehensive data
- Website: https://flightaware.com/commercial/

## Data Model

Flights use the following internal data structure:

```javascript
{
    "flightId": "AA100-2024-01-15",
    "flightNumber": "AA100",
    "airline": "American Airlines",
    "airlineCode": "AA",
    "origin": {
        "code": "JFK",
        "city": "New York",
        "country": "United States",
        "airport": "John F. Kennedy International"
    },
    "destination": {
        "code": "LAX",
        "city": "Los Angeles",
        "country": "United States",
        "airport": "Los Angeles International"
    },
    "scheduledDeparture": "2024-01-15T10:05:00-05:00",
    "scheduledArrival": "2024-01-15T13:25:00-08:00",
    "estimatedDeparture": "2024-01-15T10:15:00-05:00",
    "estimatedArrival": "2024-01-15T13:35:00-08:00",
    "actualDeparture": null,
    "actualArrival": null,
    "status": "enroute",
    "terminal": {
        "departure": "8",
        "arrival": "4"
    },
    "gate": {
        "departure": "B22",
        "arrival": "B45"
    },
    "aircraft": {
        "type": "Boeing 777-300ER",
        "registration": "N728AN"
    },
    "position": {
        "latitude": 38.8977,
        "longitude": -97.8395,
        "altitude": 35000,
        "heading": 270
    }
}
```

### Status Values

- `scheduled` - Flight scheduled for future departure
- `enroute` - Flight is in the air
- `landed` - Flight has arrived at destination
- `delayed` - Flight is delayed
- `cancelled` - Flight has been cancelled
- `diverted` - Flight has been diverted to alternate airport

## Deployment

### GitHub Pages

1. Push this repository to GitHub
2. Go to repository Settings → Pages
3. Set source to "Deploy from a branch" and select `main` branch
4. Your site will be available at `https://username.github.io/repository-name/`

### Netlify

1. Push your repository to GitHub
2. Import to Netlify
3. Netlify will auto-detect it as a static site
4. Deploy

### Vercel

1. Push your repository to GitHub
2. Import to Vercel
3. Vercel will auto-detect it as a static site
4. Deploy

## Customization

### Styling

Edit `styles.css` to customize:
- Colors: Modify CSS variables in `:root`
- Typography: Change font families
- Layout: Adjust grid and spacing values
- Status badge colors: Change status color variables

### Functionality

Edit `app.js` to:
- Polling interval: Change `CONFIG.POLLING_INTERVAL`
- Add new features
- Modify search behavior
- Integrate with real APIs

## Security Considerations

⚠️ **Important**: When using a real API in production:

1. **Never expose API keys** in client-side code
2. Use a backend proxy to make API calls
3. Keep `config.js` gitignored (it already is)
4. Use environment variables for sensitive data
5. Implement rate limiting on your backend

This demo uses mock data to avoid these security concerns. For production, you'll need a proper backend.

## Browser Support

- Chrome/Edge (latest)
- Firefox (latest)
- Safari (latest)
- Mobile browsers (iOS Safari, Chrome Mobile)

## Accessibility

This app includes:
- Semantic HTML5 markup
- ARIA labels and roles
- Keyboard navigation support
- Screen reader friendly
- Focus indicators
- Skip link for keyboard users
- High contrast text

## Limitations

- Demo uses mock data (not real-time flight information)
- No user authentication (uses local storage)
- Limited by API rate limits when using real data
- Browser local storage can be cleared by users

## License

Educational Use Only

## Disclaimer

Flight data displayed is for demonstration purposes only. Always verify flight information with official sources such as:
- Airline websites
- Airport websites
- Official flight tracking services

The developers are not responsible for any errors or omissions in flight information.