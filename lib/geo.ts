export interface Bounds {
  north: number;
  south: number;
  east: number;
  west: number;
}

export interface Coordinate {
  lat: number;
  lng: number;
}

/**
 * Calculate bounds that encompass all points with padding
 */
export function calculateBounds(
  points: Coordinate[],
  padding = 0.1
): Bounds | null {
  if (!points || points.length === 0) return null;

  let minLat = Infinity;
  let maxLat = -Infinity;
  let minLng = Infinity;
  let maxLng = -Infinity;

  for (const point of points) {
    minLat = Math.min(minLat, point.lat);
    maxLat = Math.max(maxLat, point.lat);
    minLng = Math.min(minLng, point.lng);
    maxLng = Math.max(maxLng, point.lng);
  }

  const latPadding = (maxLat - minLat) * padding || 0.5;
  const lngPadding = (maxLng - minLng) * padding || 0.5;

  return {
    north: maxLat + latPadding,
    south: Math.max(-90, minLat - latPadding),
    east: maxLng + lngPadding,
    west: minLng - lngPadding,
  };
}

/**
 * Calculate center point of bounds
 */
export function getBoundsCenter(bounds: Bounds): Coordinate {
  return {
    lat: (bounds.north + bounds.south) / 2,
    lng: (bounds.east + bounds.west) / 2,
  };
}

/**
 * Calculate distance between two points using Haversine formula (in km)
 */
export function calculateDistance(
  point1: Coordinate,
  point2: Coordinate
): number {
  const R = 6371; // Earth's radius in km
  const dLat = toRadians(point2.lat - point1.lat);
  const dLng = toRadians(point2.lng - point1.lng);

  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos(toRadians(point1.lat)) *
      Math.cos(toRadians(point2.lat)) *
      Math.sin(dLng / 2) *
      Math.sin(dLng / 2);

  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return R * c;
}

function toRadians(degrees: number): number {
  return degrees * (Math.PI / 180);
}

/**
 * Convert speed to display string
 */
export function formatSpeed(speedKnots?: number): string {
  if (!speedKnots) return 'N/A';
  const kmh = Math.round(speedKnots * 1.852);
  return `${kmh} km/h`;
}

/**
 * Convert altitude to display string
 */
export function formatAltitude(altitudeFeet?: number): string {
  if (!altitudeFeet) return 'N/A';
  return `${Math.round(altitudeFeet)} ft`;
}

/**
 * Format airport code
 */
export function formatAirportCode(code: string): string {
  return code.toUpperCase();
}

/**
 * Format time for display
 */
export function formatTime(isoString?: string): string {
  if (!isoString) return 'N/A';

  const date = new Date(isoString);
  if (isNaN(date.getTime())) return 'N/A';

  return date.toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
  });
}

/**
 * Format date for display
 */
export function formatDate(isoString?: string): string {
  if (!isoString) return 'N/A';

  const date = new Date(isoString);
  if (isNaN(date.getTime())) return 'N/A';

  return date.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
  });
}

/**
 * Format datetime for display
 */
export function formatDateTime(isoString?: string): string {
  if (!isoString) return 'N/A';

  const date = new Date(isoString);
  if (isNaN(date.getTime())) return 'N/A';

  return date.toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
  });
}

/**
 * Calculate flight progress (0-1)
 */
export function calculateFlightProgress(
  scheduledDeparture: string,
  scheduledArrival: string,
  currentStatus: string
): number {
  if (currentStatus === 'landed' || currentStatus === 'cancelled') {
    return 1;
  }

  if (currentStatus === 'scheduled') {
    return 0;
  }

  const now = new Date().getTime();
  const departure = new Date(scheduledDeparture).getTime();
  const arrival = new Date(scheduledArrival).getTime();

  if (now <= departure) return 0;
  if (now >= arrival) return 1;

  return (now - departure) / (arrival - departure);
}

/**
 * Get status color class
 */
export function getStatusColor(status: string): string {
  const colors: Record<string, string> = {
    scheduled: 'bg-blue-100 text-blue-800',
    active: 'bg-green-100 text-green-800',
    landed: 'bg-gray-100 text-gray-800',
    diverted: 'bg-orange-100 text-orange-800',
    cancelled: 'bg-red-100 text-red-800',
    unknown: 'bg-gray-100 text-gray-800',
  };
  return colors[status] || colors.unknown;
}

/**
 * Get status label
 */
export function getStatusLabel(status: string): string {
  const labels: Record<string, string> = {
    scheduled: 'Scheduled',
    active: 'In Flight',
    landed: 'Landed',
    diverted: 'Diverted',
    cancelled: 'Cancelled',
    unknown: 'Unknown',
  };
  return labels[status] || labels.unknown;
}

/**
 * Format delay in minutes
 */
export function formatDelay(minutes?: number): string {
  if (!minutes || minutes === 0) return 'On Time';
  if (minutes > 0) return `+${minutes} min`;
  return `${minutes} min`;
}