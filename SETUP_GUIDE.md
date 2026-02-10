# Flight Tracker App - Setup Guide

## Quick Start

This is a complete Flight Tracker PWA that allows users to search for flights by route and track them in real-time.

### 1. Install Dependencies

```bash
npm install
# or
yarn install
# or
pnpm install
```

### 2. Get API Key

Get a free API key from Aviationstack:

1. Visit https://aviationstack.com/
2. Sign up for a free account (500 requests/month, no credit card required)
3. Go to your dashboard to get your API Access Key
4. Copy the key (starts with letters/numbers)

### 3. Configure Environment

Create a `.env.local` file in the root directory:

```bash
cp .env.example .env.local
```

Then edit `.env.local` and add your API key:

```env
AVIATIONSTACK_API_KEY=your_actual_api_key_here
NEXT_PUBLIC_APP_URL=http://localhost:3000
```

### 4. Run the App

```bash
npm run dev
```

Open http://localhost:3000 in your browser.

### 5. Test the App

1. Enter departure airport code (e.g., "JFK")
2. Enter arrival airport code (e.g., "LAX")
3. Select today's date
4. Click "Search Flights"
5. Select a flight from the results
6. View the flight details and live position on the map

## Features

- ✅ Flight search by route (departure → arrival)
- ✅ Flight status display (scheduled, active, landed, etc.)
- ✅ Live position tracking on interactive map
- ✅ Real-time speed, altitude, and heading
- ✅ Auto-refresh for active flights (every 30 seconds)
- ✅ Mobile-first PWA design
- ✅ Airport and aircraft information
- ✅ Terminal and gate details

## API Endpoints

- `POST /api/flights/search` - Search flights by route
- `GET /api/flights/[flightId]` - Get flight details
- `GET /api/flights/[flightId]/track` - Get flight position
- `GET /api/health` - Health check

## Rate Limiting

- Search: 30 requests/minute per IP
- Flight details: 60 requests/minute per IP

## Common Airport Codes

**US:**
- JFK - New York (John F. Kennedy)
- LAX - Los Angeles
- ORD - Chicago O'Hare
- ATL - Atlanta
- SFO - San Francisco

**International:**
- LHR - London Heathrow
- CDG - Paris Charles de Gaulle
- DXB - Dubai
- HKG - Hong Kong

## Troubleshooting

**"Service configuration error"**
- Make sure AVIATIONSTACK_API_KEY is set in `.env.local`

**"No Flights Found"**
- Verify airport codes are correct (3-4 letters)
- Try a different date
- Some routes may not have daily flights

**"Map not loading"**
- Check internet connection
- Open browser console for errors

## Deployment

To deploy to Vercel:

1. Push code to GitHub
2. Import project in Vercel
3. Add AVIATIONSTACK_API_KEY as environment variable
4. Deploy

## Notes

- Aviationstack free tier: 500 requests/month
- Live position data is only available for some flights
- Position data refreshes every time you select a flight
- Active flights auto-refresh every 30 seconds

Enjoy tracking flights! ✈️