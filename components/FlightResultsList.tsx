'use client';

import { FlightSearchResult } from '@/types';
import { getStatusColor, getStatusLabel, formatTime, formatDate } from '@/lib/geo';
import { CheckCircle, RefreshCw } from 'lucide-react';

interface FlightResultsListProps {
  results: FlightSearchResult[];
  onSelectFlight: (flightId: string) => void;
  onSearchAgain: () => void;
}

export function FlightResultsList({ results, onSelectFlight, onSearchAgain }: FlightResultsListProps) {
  if (results.length === 0) {
    return (
      <div className="card text-center py-8">
        <div className="bg-gray-100 w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4">
          <CheckCircle className="w-8 h-8 text-gray-400" />
        </div>
        <h3 className="text-lg font-semibold text-gray-900 mb-2">No Flights Found</h3>
        <p className="text-gray-600 mb-6">
          We couldn't find any flights matching your search. Try different airport codes or date.
        </p>
        <button
          onClick={onSearchAgain}
          className="btn-secondary flex items-center justify-center gap-2 mx-auto"
        >
          <RefreshCw className="w-4 h-4" />
          Search Again
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-gray-900">
          {results.length} Flight{results.length !== 1 ? 's' : ''} Found
        </h3>
        <button
          onClick={onSearchAgain}
          className="text-sm text-primary-600 hover:text-primary-700 flex items-center gap-1"
        >
          <RefreshCw className="w-4 h-4" />
          New Search
        </button>
      </div>

      <div className="space-y-3">
        {results.map((flight) => (
          <button
            key={flight.id}
            onClick={() => onSelectFlight(flight.id)}
            className="w-full text-left p-4 bg-white hover:bg-gray-50 border border-gray-200 hover:border-primary-300 rounded-xl transition-all active:scale-[0.98]"
          >
            <div className="flex items-center justify-between mb-3">
              <div>
                <span className="text-lg font-bold text-gray-900">{flight.flightNumber}</span>
                {flight.airline && (
                  <span className="text-sm text-gray-600 ml-2">{flight.airline.name}</span>
                )}
              </div>
              <span
                className={`px-3 py-1 rounded-full text-xs font-medium ${getStatusColor(
                  flight.status
                )}`}
              >
                {getStatusLabel(flight.status)}
              </span>
            </div>

            <div className="flex items-center gap-4">
              <div className="flex-shrink-0 text-center">
                <div className="text-2xl font-bold text-gray-900">
                  {flight.departure.code}
                </div>
                <div className="text-xs text-gray-500">
                  {formatTime(flight.scheduledDeparture)}
                </div>
              </div>

              <div className="flex-1 flex items-center">
                <div className="w-2 h-2 rounded-full bg-gray-900 flex-shrink-0" />
                <div className="flex-1 border-t-2 border-dashed border-gray-300 mx-2" />
                <div className="w-2 h-2 rounded-full bg-gray-300 flex-shrink-0" />
              </div>

              <div className="flex-shrink-0 text-center">
                <div className="text-2xl font-bold text-gray-900">{flight.arrival.code}</div>
                <div className="text-xs text-gray-500">
                  {formatTime(flight.scheduledArrival)}
                </div>
              </div>
            </div>

            <div className="mt-3 flex items-center justify-between">
              <div className="text-xs text-gray-500">
                {formatDate(flight.scheduledDeparture)}
              </div>
              {flight.estimatedArrival && flight.status === 'active' && (
                <div className="text-xs text-primary-600 font-medium">
                  ETA: {formatTime(flight.estimatedArrival)}
                </div>
              )}
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}