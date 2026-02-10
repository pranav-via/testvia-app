// Flight Tracker Types

export type FlightStatus = 'scheduled' | 'active' | 'landed' | 'diverted' | 'cancelled' | 'unknown';

export interface Airport {
  code: string;
  name: string;
  city: string;
  country: string;
  timezone?: string;
}

export interface Position {
  latitude: number;
  longitude: number;
  altitude?: number;
  heading?: number;
  speed?: number;
}

export interface FlightTrackPoint {
  latitude: number;
  longitude: number;
  altitude?: number;
  speed?: number;
  heading?: number;
  timestamp?: string;
}

export interface Flight {
  id: string;
  flightNumber: string;
  airline?: {
    name: string;
    code: string;
  };
  callsign?: string;
  status: FlightStatus;
  departure: Airport;
  arrival: Airport;
  scheduledDeparture: string;
  scheduledArrival: string;
  estimatedDeparture?: string;
  estimatedArrival?: string;
  actualDeparture?: string;
  actualArrival?: string;
  departureTerminal?: string;
  departureGate?: string;
  arrivalTerminal?: string;
  arrivalGate?: string;
  aircraft?: {
    type?: string;
    registration?: string;
  };
  position?: Position;
  track?: FlightTrackPoint[];
  lastUpdated?: string;
}

export interface FlightSearchResult {
  id: string;
  flightNumber: string;
  airline?: {
    name: string;
    code: string;
  };
  status: FlightStatus;
  departure: Airport;
  arrival: Airport;
  scheduledDeparture: string;
  scheduledArrival: string;
  estimatedDeparture?: string;
  estimatedArrival?: string;
}

export interface FlightSearchRequest {
  from?: string;
  to?: string;
  date?: string;
  flightNumber?: string;
}

export interface ErrorResponse {
  error: string;
  details?: string;
}

// API Response Types for Aviationstack
interface AviationstackFlight {
  flight_date: string;
  flight_status: string;
  departure: {
    airport: string;
    timezone: string;
    iata: string;
    icao: string;
    terminal: string;
    gate: string;
    delay: number;
    scheduled: string;
    estimated: string;
    actual: string;
    estimated_runway: string;
    actual_runway: string;
  };
  arrival: {
    airport: string;
    timezone: string;
    iata: string;
    icao: string;
    terminal: string;
    gate: string;
    baggage: string;
    delay: number;
    scheduled: string;
    estimated: string;
    actual: string;
    estimated_runway: string;
    actual_runway: string;
  };
  airline: {
    name: string;
    iata: string;
    icao: string;
  };
  flight: {
    number: string;
    iata: string;
    icao: string;
    codeshared: any;
  };
  aircraft: {
    registration: string;
    iata: string;
    icao: string;
    icao24: string;
  };
  live?: {
    updated: string;
    latitude: number;
    longitude: number;
    altitude: number;
    direction: number;
    speed_horizontal: number;
    speed_vertical: number;
    is_ground: boolean;
  };
}

interface AviationstackResponse {
  data: AviationstackFlight[];
  pagination?: {
    limit: number;
    offset: number;
    total: number;
    count: number;
  };
  error?: {
    code: number;
    message: string;
  };
}