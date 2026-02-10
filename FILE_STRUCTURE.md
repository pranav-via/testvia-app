# Flight Tracker - Complete File Structure

```
flight-tracker-pwa/
│
├── app/
│   ├── api/
│   │   ├── flights/
│   │   │   ├── [flightId]/
│   │   │   │   ├── route.ts              # GET /api/flights/:id - Flight details
│   │   │   │   └── track/
│   │   │   │       └── route.ts          # GET /api/flights/:id/track - Position data
│   │   │   └── search/
│   │   │       └── route.ts              # POST /api/flights/search - Search flights
│   │   └── health/
│   │       └── route.ts                  # GET /api/health - Health check
│   │
│   ├── globals.css                       # Global styles (blue theme)
│   ├── layout.tsx                        # Root layout + PWA meta tags
│   └── page.tsx                          # Main app UI (302 lines)
│
├── components/
│   ├── FlightDetailsCard.tsx             # Flight information display (158 lines)
│   ├── FlightMap.tsx                     # Interactive Leaflet map (258 lines)
│   ├── FlightResultsList.tsx             # Search results list (112 lines)
│   └── FlightSearchForm.tsx              # Route search form (116 lines)
│
├── lib/
│   ├── flightProvider.ts                 # Aviationstack API client (232 lines)
│   └── geo.ts                            # Map/geo utilities (217 lines)
│
├── types/
│   └── index.ts                          # TypeScript definitions (162 lines)
│
├── public/
│   ├── icon-192.svg                      # App icon (192x192)
│   ├── icon-512.svg                      # App icon (512x512)
│   └── manifest.json                     # PWA manifest (24 lines)
│
├── .env.example                          # Environment template (7 lines)
├── DEPLOYMENT.md                         # Deployment guide
├── eslintrc.json                         # ESLint config
├── IMPLEMENTATION_SUMMARY.md             # Implementation details
├── next.config.js                        # Next.js config
├── package.json                          # Dependencies
├── postcss.config.js                     # PostCSS config
├── README.md                             # Full documentation (376 lines)
├── SETUP_GUIDE.md                        # Quick start guide (126 lines)
├── tailwind.config.ts                    # Tailwind config (blue theme)
└── tsconfig.json                         # TypeScript config
```

## File Summary

| Category | Count | Files |
|----------|-------|-------|
| API Routes | 4 | search, details, track, health |
| UI Components | 4 | SearchForm, ResultsList, DetailsCard, FlightMap |
| Library Files | 2 | flightProvider, geo |
| Configuration | 7 | layout, tailwind, package.json, etc. |
| Documentation | 4 | README, SETUP_GUIDE, IMPLEMENTATION_SUMMARY, FILE_STRUCTURE |

## Total Lines of Code

| Type | Lines |
|------|-------|
| API Routes | ~380 |
| UI Components | ~644 |
| Libraries | ~449 |
| Main Page | ~302 |
| Types | ~162 |
| **Total Application Code** | **~1,937** |

## Key Features by File

### app/page.tsx
- View state management (search/results/details)
- Search handling and error display
- Flight selection logic
- Auto-polling for active flights
- Loading overlays

### app/api/flights/search/route.ts
- POST endpoint for route searches
- Input validation (airport codes, dates)
- Rate limiting (30 req/min)
- Error handling

### app/api/flights/[flightId]/route.ts
- GET endpoint for flight details
- Rate limiting (60 req/min)
- Flight ID parsing

### app/api/flights/[flightId]/track/route.ts
- GET endpoint for position data
- Track data retrieval
- Error handling

### components/FlightMap.tsx
- Leaflet map dynamic loading
- Custom aircraft markers with rotation
- Airport markers (departure/arrival)
- Polyline track display
- Auto-fit bounds

### lib/flightProvider.ts
- Aviationstack API integration
- Data normalization
- Flight/track/search functions
- Status mapping

### lib/geo.ts
- Bounds calculation
- Distance calculation (Haversine)
- Time/date formatting
- Status color/label helpers
- Progress calculation

### components/FlightDetailsCard.tsx
- Flight number/airline display
- Route information (departure/arrival)
- Times (scheduled/estimated/actual)
- Terminal/gate info
- Live position panel

### components/FlightResultsList.tsx
- Results list with status badges
- Route visualization
- Time display
- Selection handling

### components/FlightSearchForm.tsx
- From/to airport inputs
- Date picker
- Form validation
- Submit handling

## API Endpoints Summary

| Method | Endpoint | Purpose | Rate Limit |
|--------|----------|---------|------------|
| POST | /api/flights/search | Search by route | 30/min |
| GET | /api/flights/:id | Get flight details | 60/min |
| GET | /api/flights/:id/track | Get position data | 60/min |
| GET | /api/health | Health check | Unlimited |

## Dependencies

### Runtime
- `next` (14.2.3) - React framework
- `react` (18.3.1) - UI library
- `react-dom` (18.3.1) - DOM rendering
- `lucide-react` (0.378.0) - Icons

### Dev Dependencies
- `typescript` - Type checking
- `@types/*` - Type definitions
- `tailwindcss` - Styling
- `eslint` - Code linting

### External Services (Runtime)
- `aviationstack.com` - Flight data API
- `unpkg.com` - Leaflet map CDN

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| AVIATIONSTACK_API_KEY | Yes | Flight data API key |
| NEXT_PUBLIC_APP_URL | Optional | Base URL for the app |

## Color Palette (Blue Theme)

| Color | Hex | Usage |
|-------|-----|-------|
| Primary | #2563eb | Buttons, links, accents |
| Primary Light | #3b82f6 | Hover states |
| Success | #22c55e | Active flights, departure |
| Warning | #f97316 | Diverted flights |
| Error | #ef4444 | Cancelled flights, arrival |
| Gray | #6b7280 | Secondary text |

## PWA Features

- ✅ Installable on home screen
- ✅ Standalone display mode
- ✅ Theme color (#2563eb)
- ✅ App icons (192x192, 512x512)
- ✅ Responsive design
- ✅ Touch-friendly UI

## Browser Support

- Chrome/Edge 80+
- Firefox 75+
- Safari 13+
- Mobile browsers (iOS Chrome/Safari)

---

**All files created and configured!**
**Ready for deployment with API key.**