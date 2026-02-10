'use client';

import { useEffect, useRef, useState } from 'react';
import { Flight, FlightTrackPoint } from '@/types';
import { calculateBounds, Coordinate } from '@/lib/geo';
import { MapPin, Plane } from 'lucide-react';

interface FlightMapProps {
  flight: Flight;
  track?: FlightTrackPoint[];
}

declare global {
  interface Window {
    L: any;
  }
}

export function FlightMap({ flight, track = [] }: FlightMapProps) {
  const mapRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<any>(null);
  const [isLoaded, setIsLoaded] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // Only load Leaflet if not already loaded
    if (typeof window !== 'undefined' && !window.L) {
      const script = document.createElement('script');
      script.src = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';
      script.async = true;
      script.onload = () => {
        const link = document.createElement('link');
        link.rel = 'stylesheet';
        link.href = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';
        document.head.appendChild(link);
        setIsLoaded(true);
      };
      script.onerror = () => {
        setError('Failed to load map');
      };
      document.body.appendChild(script);
    } else if (typeof window !== 'undefined' && window.L) {
      setIsLoaded(true);
    }

    return () => {
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
      }
    };
  }, []);

  useEffect(() => {
    if (!isLoaded || !mapRef.current || typeof window === 'undefined' || !window.L) {
      return;
    }

    const L = window.L;

    // Initialize map if not exists
    if (!mapInstanceRef.current) {
      mapInstanceRef.current = L.map(mapRef.current, {
        center: [0, 0],
        zoom: 3,
      });

      // Add OpenStreetMap tiles
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors',
        maxZoom: 13,
      }).addTo(mapInstanceRef.current);
    }

    const map = mapInstanceRef.current;

    // Clear existing layers
    map.eachLayer((layer: any) => {
      if (!layer._url) {
        map.removeLayer(layer);
      }
    });

    // Create points for bounds calculation
    const points: Coordinate[] = [
      {
        lat: flight.departure.latitude || 40.7128, // Default to NYC if no coords
        lng: flight.departure.longitude || -74.0060,
      },
      {
        lat: flight.arrival.latitude || 34.0522, // Default to LA if no coords
        lng: flight.arrival.longitude || -118.2437,
      },
    ];

    // Add track points if available
    if (track.length > 0) {
      track.forEach(point => {
        points.push({ lat: point.latitude, lng: point.longitude });
      });

      // Draw track polyline
      const trackLatLngs = track.map(p => [p.latitude, p.longitude]);
      L.polyline(trackLatLngs, {
        color: '#2563eb',
        weight: 3,
        opacity: 0.7,
        dashArray: '10, 10',
      }).addTo(map);
    }

    // Add current position if available
    let planeMarker: any = null;
    if (flight.position && flight.position.latitude && flight.position.longitude) {
      points.push({
        lat: flight.position.latitude,
        lng: flight.position.longitude,
      });

      // Create custom plane icon
      const planeIcon = L.divIcon({
        html: `<div style="
          background: #2563eb;
          width: 32px;
          height: 32px;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          box-shadow: 0 2px 8px rgba(0,0,0,0.3);
          border: 3px solid white;
          transform: rotate(${flight.position.heading || 0}deg);
        ">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="white">
            <path d="M21 16v-2l-8-5V3.5c0-.83-.67-1.5-1.5-1.5S10 2.67 10 3.5V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5l8 2.5z"/>
          </svg>
        </div>`,
        className: 'plane-marker',
        iconSize: [32, 32],
        iconAnchor: [16, 16],
      });

      planeMarker = L.marker([flight.position.latitude, flight.position.longitude], {
        icon: planeIcon,
      }).addTo(map);

      // Add tooltip
      planeMarker.bindTooltip(
        `<div class="font-semibold">${flight.flightNumber}</div>
         <div class="text-sm">Speed: ${Math.round((flight.position.speed || 0) * 1.852)} km/h</div>
         <div class="text-sm">Alt: ${Math.round(flight.position.altitude || 0)} ft</div>`,
        { direction: 'top', offset: [0, -20] }
      );
    }

    // Add departure marker
    const depIcon = L.divIcon({
      html: `<div style="
        background: #22c55e;
        width: 24px;
        height: 24px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 2px 4px rgba(0,0,0,0.2);
        border: 2px solid white;
        font-weight: bold;
        color: white;
        font-size: 12px;
      ">${flight.departure.code}</div>`,
      className: 'airport-marker',
      iconSize: [24, 24],
      iconAnchor: [12, 12],
    });

    L.marker(
      [points[0].lat, points[0].lng],
      { icon: depIcon }
    )
      .addTo(map)
      .bindTooltip(`
        <div class="font-semibold">${flight.departure.code}</div>
        <div class="text-sm text-gray-600">${flight.departure.name}</div>
      `);

    // Add arrival marker
    const arrIcon = L.divIcon({
      html: `<div style="
        background: #ef4444;
        width: 24px;
        height: 24px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 2px 4px rgba(0,0,0,0.2);
        border: 2px solid white;
        font-weight: bold;
        color: white;
        font-size: 12px;
      ">${flight.arrival.code}</div>`,
      className: 'airport-marker',
      iconSize: [24, 24],
      iconAnchor: [12, 12],
    });

    const arrivalIndex = points.length > 2 ? points.length - 2 : 1;
    L.marker(
      [points[arrivalIndex].lat, points[arrivalIndex].lng],
      { icon: arrIcon }
    )
      .addTo(map)
      .bindTooltip(`
        <div class="font-semibold">${flight.arrival.code}</div>
        <div class="text-sm text-gray-600">${flight.arrival.name}</div>
      `);

    // Fit bounds
    const bounds = calculateBounds(points, 0.15);
    if (bounds) {
      map.fitBounds([
        [bounds.south, bounds.west],
        [bounds.north, bounds.east],
      ]);
    }

    // Force map to update size
    setTimeout(() => {
      map.invalidateSize();
    }, 100);

  }, [isLoaded, flight, track]);

  if (error) {
    return (
      <div className="card bg-red-50 border-red-200 text-center py-8">
        <MapPin className="w-8 h-8 text-red-600 mx-auto mb-2" />
        <p className="text-red-700">Unable to load map</p>
      </div>
    );
  }

  if (!isLoaded) {
    return (
      <div className="card bg-gray-50 text-center py-12">
        <div className="spinner w-8 h-8 border-3 border-gray-300 border-t-primary-600 rounded-full mx-auto mb-3" />
        <p className="text-gray-600">Loading map...</p>
      </div>
    );
  }

  return (
    <div className="card">
      <div ref={mapRef} className="w-full h-80 rounded-xl overflow-hidden" />
    </div>
  );
}