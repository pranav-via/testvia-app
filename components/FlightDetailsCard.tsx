'use client';

import { Flight, FlightStatus } from '@/types';
import { getStatusColor, getStatusLabel, formatTime, formatDateTime, formatSpeed, formatAltitude } from '@/lib/geo';
import { Plane, Clock, ArrowRight, Calendar, MapPin, AlertCircle } from 'lucide-react';

interface FlightDetailsCardProps {
  flight: Flight;
}

export function FlightDetailsCard({ flight }: FlightDetailsCardProps) {
  return (
    <div className="card space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-2xl font-bold text-gray-900">{flight.flightNumber}</span>
            {flight.airline && (
              <span className="text-sm text-gray-600">{flight.airline.name}</span>
            )}
          </div>
          {flight.aircraft && (
            <div className="text-sm text-gray-500 mt-1">
              {flight.aircraft.type && `${flight.aircraft.type} `}
              {flight.aircraft.registration && `(${flight.aircraft.registration})`}
            </div>
          )}
        </div>
        <span className={`px-4 py-2 rounded-full text-sm font-semibold ${getStatusColor(flight.status)}`}>
          {getStatusLabel(flight.status)}
        </span>
      </div>

      {/* Route Information */}
      <div className="bg-gray-50 rounded-xl p-6">
        <div className="flex items-center justify-between">
          {/* Departure */}
          <div className="flex-shrink-0 text-center flex-1">
            <div className="text-4xl font-bold text-gray-900 mb-1">
              {flight.departure.code}
            </div>
            <div className="text-sm text-gray-600 font-medium mb-2">
              {flight.departure.city || flight.departure.name}
            </div>
            <div className="space-y-1">
              <div className="flex items-center justify-center gap-1 text-xs text-gray-500">
                <Clock className="w-3 h-3" />
                <span>Sch: {formatTime(flight.scheduledDeparture)}</span>
              </div>
              {flight.actualDeparture && (
                <div className="text-xs text-gray-700">
                  Act: {formatTime(flight.actualDeparture)}
                </div>
              )}
              {flight.estimatedDeparture && !flight.actualDeparture && (
                <div className="text-xs text-primary-600">
                  Est: {formatTime(flight.estimatedDeparture)}
                </div>
              )}
            </div>
            {flight.departureTerminal && (
              <div className="mt-2 text-xs text-gray-500">
                <MapPin className="w-3 h-3 inline mr-1" />
                Terminal {flight.departureTerminal}
                {flight.departureGate && ` • Gate ${flight.departureGate}`}
              </div>
            )}
          </div>

          {/* Arrow */}
          <div className="flex-shrink-0 px-4">
            <div className="w-12 h-12 bg-white rounded-full flex items-center justify-center shadow-sm border">
              <ArrowRight className="w-6 h-6 text-primary-600" />
            </div>
            <div className="text-xs text-gray-500 text-center mt-1">
              {formatDate(flight.scheduledDeparture)}
            </div>
          </div>

          {/* Arrival */}
          <div className="flex-shrink-0 text-center flex-1">
            <div className="text-4xl font-bold text-gray-900 mb-1">
              {flight.arrival.code}
            </div>
            <div className="text-sm text-gray-600 font-medium mb-2">
              {flight.arrival.city || flight.arrival.name}
            </div>
            <div className="space-y-1">
              <div className="flex items-center justify-center gap-1 text-xs text-gray-500">
                <Clock className="w-3 h-3" />
                <span>Sch: {formatTime(flight.scheduledArrival)}</span>
              </div>
              {flight.actualArrival && (
                <div className="text-xs text-gray-700">
                  Act: {formatTime(flight.actualArrival)}
                </div>
              )}
              {flight.estimatedArrival && !flight.actualArrival && (
                <div className="text-xs text-primary-600">
                  Est: {formatTime(flight.estimatedArrival)}
                </div>
              )}
            </div>
            {flight.arrivalTerminal && (
              <div className="mt-2 text-xs text-gray-500">
                <MapPin className="w-3 h-3 inline mr-1" />
                Terminal {flight.arrivalTerminal}
                {flight.arrivalGate && ` • Gate ${flight.arrivalGate}`}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Live Position (if active) */}
      {flight.status === 'active' && flight.position && (
        <div className="bg-primary-50 border border-primary-200 rounded-xl p-4">
          <div className="flex items-center gap-2 mb-3">
            <div className="bg-primary-500 text-white p-1.5 rounded-lg">
              <Plane className="w-4 h-4" />
            </div>
            <span className="font-semibold text-gray-900">Live Position</span>
          </div>
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <div className="text-gray-600">Speed</div>
              <div className="font-semibold text-gray-900">{formatSpeed(flight.position.speed)}</div>
            </div>
            <div>
              <div className="text-gray-600">Altitude</div>
              <div className="font-semibold text-gray-900">{formatAltitude(flight.position.altitude)}</div>
            </div>
            <div>
              <div className="text-gray-600">Heading</div>
              <div className="font-semibold text-gray-900">{flight.position.heading}°</div>
            </div>
            <div>
              <div className="text-gray-600">Lat/Lon</div>
              <div className="font-semibold text-gray-900">
                {flight.position.latitude.toFixed(2)}, {flight.position.longitude.toFixed(2)}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Timestamp */}
      {flight.lastUpdated && (
        <div className="text-xs text-gray-500 flex items-center justify-center gap-1">
          <AlertCircle className="w-3 h-3" />
          Last updated: {formatDateTime(flight.lastUpdated)}
        </div>
      )}
    </div>
  );
}