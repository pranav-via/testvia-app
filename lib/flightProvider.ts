import {
  Flight,
  FlightSearchResult,
  FlightTrackPoint,
  FlightStatus,
  FlightSearchRequest,
  AviationstackResponse,
  AviationstackFlight,
} from '@/types';

const API_KEY = process.env.AVIATIONSTACK_API_KEY;
const BASE_URL = 'https://api.aviationstack.com/v1';

function mapStatus(status: string): FlightStatus {
  const statusMap: Record<string, FlightStatus> = {
    'scheduled': 'scheduled',
    'active': 'active',
    'landed': 'landed',
    'diverted': 'diverted',
    'cancelled': 'cancelled',
    'incidents': 'diverted',
    'unknown': 'unknown',
  };
  return statusMap[status.toLowerCase()] || 'unknown';
}

function normalizeAirport(data: any) {
  return {
    code: data.iata || data.icao || '',
    name: data.airport || '',
    city: '',
    country: '',
    timezone: data.timezone,
  };
}

function normalizePosition(live: any) {
  if (!live) return undefined;
  return {
    latitude: live.latitude,
    longitude: live.longitude,
    altitude: live.altitude,
    heading: live.direction,
    speed: live.speed_horizontal,
  };
}

function normalizeFlight(data: AviationstackFlight): Flight {
  return {
    id: `${data.flight.iata}-${data.flight_date}-${data.departure.iata}-${data.arrival.iata}`,
    flightNumber: `${data.airline.iata}${data.flight.number}`,
    airline: {
      name: data.airline.name,
      code: data.airline.iata,
    },
    callsign: data.flight.iata,
    status: mapStatus(data.flight_status),
    departure: normalizeAirport(data.departure),
    arrival: normalizeAirport(data.arrival),
    scheduledDeparture: data.departure.scheduled,
    scheduledArrival: data.arrival.scheduled,
    estimatedDeparture: data.departure.estimated || data.departure.actual_runway,
    estimatedArrival: data.arrival.estimated || data.arrival.actual_runway,
    actualDeparture: data.departure.actual,
    actualArrival: data.arrival.actual,
    departureTerminal: data.departure.terminal || undefined,
    departureGate: data.departure.gate || undefined,
    arrivalTerminal: data.arrival.terminal || undefined,
    arrivalGate: data.arrival.gate || undefined,
    aircraft: {
      type: data.aircraft.iata,
      registration: data.aircraft.registration,
    },
    position: normalizePosition(data.live),
    lastUpdated: data.live?.updated,
  };
}

function normalizeFlightSearchResult(data: AviationstackFlight): FlightSearchResult {
  return {
    id: `${data.flight.iata}-${data.flight_date}-${data.departure.iata}-${data.arrival.iata}`,
    flightNumber: `${data.airline.iata}${data.flight.number}`,
    airline: {
      name: data.airline.name,
      code: data.airline.iata,
    },
    status: mapStatus(data.flight_status),
    departure: normalizeAirport(data.departure),
    arrival: normalizeAirport(data.arrival),
    scheduledDeparture: data.departure.scheduled,
    scheduledArrival: data.arrival.scheduled,
    estimatedDeparture: data.departure.estimated || data.departure.actual_runway,
    estimatedArrival: data.arrival.estimated || data.arrival.actual_runway,
  };
}

export async function searchFlights(request: FlightSearchRequest): Promise<FlightSearchResult[]> {
  if (!API_KEY) {
    throw new Error('AVIATIONSTACK_API_KEY not configured');
  }

  const params = new URLSearchParams({
    access_key: API_KEY,
    limit: '10',
  });

  if (request.flightNumber) {
    // Match flight number (e.g., "AA100")
    const match = request.flightNumber.match(/^([A-Za-z]{2})(\d+)$/);
    if (match) {
      params.append('airline_iata', match[1]);
      params.append('flight_number', match[2]);
    } else {
      params.append('flight_iata', request.flightNumber.toUpperCase());
    }
  }

  if (request.from) {
    params.append('dep_iata', request.from.toUpperCase());
  }

  if (request.to) {
    params.append('arr_iata', request.to.toUpperCase());
  }

  if (request.date) {
    params.append('flight_date', request.date);
  } else {
    // Default to today's date if not specified
    const today = new Date().toISOString().split('T')[0];
    params.append('flight_date', today);
  }

  const url = `${BASE_URL}/flights?${params.toString()}`;

  try {
    const response = await fetch(url);
    const data: AviationstackResponse = await response.json();

    if (data.error) {
      throw new Error(data.error.message || 'API error occurred');
    }

    if (!data.data || data.data.length === 0) {
      return [];
    }

    return data.data.map(normalizeFlightSearchResult);
  } catch (error) {
    console.error('Flight search error:', error);
    throw error instanceof Error ? error : new Error('Failed to search flights');
  }
}

export async function getFlight(flightId: string): Promise<Flight | null> {
  if (!API_KEY) {
    throw new Error('AVIATIONSTACK_API_KEY not configured');
  }

  // Parse the ID to extract flight info
  // ID format: airline-date-dep-arr (e.g., AA123-2024-01-15-JFK-LAX)
  const parts = flightId.split('-');
  if (parts.length < 5) {
    throw new Error('Invalid flight ID format');
  }

  const flightCode = parts[0]; // AA123
  const date = parts.slice(1, 4).join('-'); // 2024-01-15
  const depIata = parts[4];
  const arrIata = parts[5];

  // Parse airline and flight number
  const airlineMatch = flightCode.match(/^([A-Za-z]{2})(\d+)$/);
  if (!airlineMatch) {
    throw new Error('Invalid flight number format');
  }

  const airlineIata = airlineMatch[1];
  const flightNumber = airlineMatch[2];

  const params = new URLSearchParams({
    access_key: API_KEY,
    limit: '1',
    airline_iata: airlineIata,
    flight_number: flightNumber,
    flight_date: date,
    dep_iata: depIata,
    arr_iata: arrIata,
  });

  const url = `${BASE_URL}/flights?${params.toString()}`;

  try {
    const response = await fetch(url);
    const data: AviationstackResponse = await response.json();

    if (data.error) {
      throw new Error(data.error.message || 'API error occurred');
    }

    if (!data.data || data.data.length === 0) {
      return null;
    }

    return normalizeFlight(data.data[0]);
  } catch (error) {
    console.error('Get flight error:', error);
    throw error instanceof Error ? error : new Error('Failed to get flight details');
  }
}

export async function getFlightTrack(flightId: string): Promise<FlightTrackPoint[] | null> {
  // Aviationstack doesn't provide historical track data in the free tier
  // We'll return current position if available
  const flight = await getFlight(flightId);

  if (!flight || !flight.position) {
    return null;
  }

  // Return single point with current position
  return [
    {
      latitude: flight.position.latitude,
      longitude: flight.position.longitude,
      altitude: flight.position.altitude,
      heading: flight.position.heading,
      speed: flight.position.speed,
      timestamp: flight.lastUpdated,
    },
  ];
}