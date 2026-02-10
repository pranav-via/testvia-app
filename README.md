# Flight Tracker PWA

A Progressive Web App (PWA) that lets you search for flights by route and track their real-time status and position.

## Features

- 🔍 **Route Search**: Search for flights by departure and arrival airport codes
- ✈️ **Flight Status**: View scheduled, estimated, and actual departure/arrival times
- 🗺️ **Live Map**: Track flights in real-time on an interactive map
- 📱 **Mobile-First PWA**: Works as a standalone app on mobile devices
- 🔄 **Auto-Refresh**: Polling updates for active flights every 30 seconds
- 📍 **Live Position**: View current speed, altitude, and heading for in-flight aircraft

## Tech Stack

- **Frontend**: Next.js 14, React, TypeScript, Tailwind CSS
- **Flight Data**: Aviationstack API (free tier available)
- **Maps**: Leaflet with OpenStreetMap tiles
- **Icons**: Lucide React
- **Deployment**: Can be deployed to Vercel, Netlify, or any Node.js host

## Setup Instructions

### Prerequisites

- Node.js 18+ installed
- npm, yarn, or pnpm package manager

### 1. Install Dependencies

```bash
npm install
# or
yarn install
# or
pnpm install
```

### 2. Set Up Environment Variables

Copy `.env.example` to `.env.local`:

```bash
cp .env.example .env.local
```

Then add your API key to `.env.local`:

```env
# Aviationstack API Key - Get one from https://aviationstack.com/
AVIATIONSTACK_API_KEY=your-api-key-here

# App URL
NEXT_PUBLIC_APP_URL=http://localhost:3000
```

#### Getting an API Key

**Aviationstack API (Free Tier):**
1. Go to https://aviationstack.com/
2. Create a free account (500 requests/month)
3. Navigate to the dashboard to get your API Access Key
4. No credit card required for free tier

### 3. Run the Development Server

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
```

The app will be available at http://localhost:3000

### 4. Build for Production

```bash
npm run build
npm start
```

## PWA Installation

On mobile devices (Android Chrome or iOS Safari):

1. Open the app in your browser
2. Tap the "Share" or "Add to Home Screen" option
3. The app will be added to your home screen and work as a standalone app

## Project Structure

```
flight-tracker-pwa/
├── app/
│   ├── api/
│   │   ├── flights/
│   │   │   ├── search/route.ts          # Flight search endpoint
│   │   │   └── [flightId]/
│   │   │       ├── route.ts             # Flight details endpoint
│   │   │       └── track/route.ts       # Flight track endpoint
│   │   └── health/route.ts              # Health check endpoint
│   ├── layout.tsx                       # Root layout with PWA meta tags
│   ├── page.tsx                         # Main UI component
│   └── globals.css                      # Global styles
├── components/
│   ├── FlightSearchForm.tsx             # Search form component
│   ├── FlightResultsList.tsx            # Search results display
│   ├── FlightDetailsCard.tsx            # Flight details card
│   └── FlightMap.tsx                    # Interactive map component
├── lib/
│   ├── flightProvider.ts                # Aviationstack API client
│   └── geo.ts                           # Map and geo utilities
├── types/
│   └── index.ts                         # TypeScript type definitions
├── public/
│   ├── manifest.json                    # PWA manifest
│   ├── icon-192.svg                     # App icon (192x192)
│   └── icon-512.svg                     # App icon (512x512)
└── package.json
```

## How It Works

1. **Route Search**: User enters departure and arrival airport codes (e.g., JFK, LAX)
2. **Flight Discovery**: App queries Aviationstack API for flights on the selected route and date
3. **Flight Selection**: User selects a flight from the results list
4. **Live Tracking**: App fetches flight details and real-time position data
5. **Auto-Refresh**: For active flights, data auto-refreshes every 30 seconds
6. **Map Visualization**: Flight path, airports, and current position displayed on the map

## API Endpoints

### POST /api/flights/search

Search for flights by route and date.

**Request body:**
```json
{
  "from": "JFK",
  "to": "LAX",
  "date": "2024-01-15"
}
```

**Response:**
```json
{
  "success": true,
  "results": [
    {
      "id": "AA123-2024-01-15-JFK-LAX",
      "flightNumber": "AA123",
      "airline": {
        "name": "American Airlines",
        "code": "AA"
      },
      "status": "active",
      "departure": {
        "code": "JFK",
        "name": "John F Kennedy International Airport"
      },
      "arrival": {
        "code": "LAX",
        "name": "Los Angeles International Airport"
      },
      "scheduledDeparture": "2024-01-15T08:00:00+00:00",
      "scheduledArrival": "2024-01-15T11:30:00+00:00"
    }
  ],
  "count": 1
}
```

### GET /api/flights/[flightId]

Get detailed flight information by ID.

**Response:**
```json
{
  "success": true,
  "flight": {
    "id": "AA123-2024-01-15-JFK-LAX",
    "flightNumber": "AA123",
    "status": "active",
    "departure": { "code": "JFK", ... },
    "arrival": { "code": "LAX", ... },
    "position": {
      "latitude": 38.5,
      "longitude": -95.2,
      "altitude": 35000,
      "heading": 270,
      "speed": 450
    },
    ...
  }
}
```

### GET /api/flights/[flightId]/track

Get flight track/position data for the map.

**Response:**
```json
{
  "success": true,
  "track": [
    {
      "latitude": 38.5,
      "longitude": -95.2,
      "altitude": 35000,
      "heading": 270,
      "speed": 450
    }
  ],
  "count": 1
}
```

## Customization

### Switch Flight Data Provider

Edit `lib/flightProvider.ts` to use a different flight data provider:

- **Aviationstack** (current) - Free tier available, easy to use
- **FlightAware/AeroAPI** - More detailed data, requires paid subscription
- **OpenSky Network** - Real-time data for some flights, completely free
- **AirLabs API** - Free tier available, good coverage

### Add More Map Layers

Edit `components/FlightMap.tsx` to add additional map providers:

- **Mapbox** - Requires API key for premium features
- **Google Maps** - Requires API key, polished UX
- **Stamen Maps** - Beautiful map styles

### Adjust Polling Frequency

In `app/page.tsx`, modify the polling interval:

```typescript
const pollInterval = setInterval(async () => {
  // ... polling logic
}, 30000); // Change this value (in milliseconds)
```

## API Rate Limits

The app includes built-in rate limiting:
- Search endpoint: 30 requests per minute (per IP)
- Flight details: 60 requests per minute (per IP)

These limits prevent abuse and ensure fair usage of the free API tier.

## Limitations & Disclaimers

- **Free API Tier**: Aviationstack free tier is limited to 500 requests/month
- **Position Data**: Live position data is only available for some flights
- **Historical Data**: Flight track history is not available in the free tier
- **Data Accuracy**: Flight information may have delays or inaccuracies
- **Coverage**: Not all airlines or airports may be covered
- **For Demo Purposes**: This app demonstrates flight tracking capabilities

## Troubleshooting

### Map Not Loading

- Ensure you have a stable internet connection
- Check browser console for errors
- Try refreshing the page

### No Flights Found

- Verify airport codes are correct (3-4 letter codes)
- Try a different date
- Some routes may not have flights on certain days

### API Errors

- Check that `AVIATIONSTACK_API_KEY` is set in `.env.local`
- Verify you haven't exceeded the free tier limit (500 requests/month)
- Check the Aviationstack status page for API issues

### Slow Response

- Aviationstack API response time can vary
- Network latency affects response time
- Consider caching frequent searches

## Deployment

### Vercel (Recommended)

1. Push code to GitHub
2. Import project in Vercel
3. Add `AVIATIONSTACK_API_KEY` as environment variable
4. Deploy

### Other Platforms

Works on any platform that supports Next.js:
- Netlify
- Railway
- Render
- Digital Ocean App Platform
- AWS Amplify

## Environment Variables for Production

Add these in your hosting platform's environment section:

```env
AVIATIONSTACK_API_KEY=your-production-api-key
NEXT_PUBLIC_APP_URL=https://your-app-url.com
```

## Flight Status Codes

- **Scheduled**: Flight is scheduled but not yet departed
- **Active**: Flight is currently in the air
- **Landed**: Flight has arrived at its destination
- **Diverted**: Flight has been diverted to another airport
- **Cancelled**: Flight has been cancelled
- **Unknown**: Status information not available

## Airport Code Reference

Common US airport codes:
- **JFK** - New York (John F. Kennedy)
- **LAX** - Los Angeles
- **ORD** - Chicago O'Hare
- **ATL** - Atlanta
- **DFW** - Dallas/Fort Worth
- **DEN** - Denver
- **SFO** - San Francisco
- **SEA** - Seattle

International airport codes:
- **LHR** - London Heathrow
- **CDG** - Paris Charles de Gaulle
- **FRA** - Frankfurt
- **DXB** - Dubai
- **HKG** - Hong Kong
- **HND** - Tokyo Haneda

## License

MIT License - Feel free to use for personal or commercial projects.

## Contributing

Contributions welcome! Areas for improvement:
- Add historical flight track data visualization
- Implement offline caching for previously viewed flights
- Add more map layer options (satellite, terrain)
- Support for searching by flight number
- Multi-language support
- Flight alerts and notifications
- Airport information pages

## Support

For issues or questions:
- Check the troubleshooting section
- Review Aviationstack API documentation
- Open an issue on GitHub

---

Built with ❤️ using Next.js, Aviationstack, and Leaflet