'use client';

import { useState } from 'react';
import { Search, Plane } from 'lucide-react';

interface FlightSearchFormProps {
  onSearch: (from: string, to: string, date: string) => void;
  loading: boolean;
}

export function FlightSearchForm({ onSearch, loading }: FlightSearchFormProps) {
  const [from, setFrom] = useState('');
  const [to, setTo] = useState('');
  const [date, setDate] = useState(new Date().toISOString().split('T')[0]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (from && to) {
      onSearch(from, to, date);
    }
  };

  return (
    <div className="card space-y-6">
      <div className="text-center">
        <div className="bg-primary-100 w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4">
          <Plane className="w-8 h-8 text-primary-600" />
        </div>
        <h2 className="text-xl font-bold text-gray-900 mb-2">Track Flights</h2>
        <p className="text-gray-600 text-sm">
          Search for flights by route to track their status
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid grid-cols-[1fr_auto_1fr] gap-2 items-center">
          <div>
            <label htmlFor="from" className="block text-sm font-medium text-gray-700 mb-1">
              From
            </label>
            <input
              id="from"
              type="text"
              value={from}
              onChange={(e) => setFrom(e.target.value.toUpperCase())}
              placeholder="e.g., JFK"
              maxLength={4}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 text-center text-lg font-semibold"
              disabled={loading}
            />
          </div>

          <div className="flex items-center justify-center pt-6">
            <div className="bg-primary-500 text-white p-2 rounded-full">
              <Plane className="w-4 h-4 transform rotate-90" />
            </div>
          </div>

          <div>
            <label htmlFor="to" className="block text-sm font-medium text-gray-700 mb-1">
              To
            </label>
            <input
              id="to"
              type="text"
              value={to}
              onChange={(e) => setTo(e.target.value.toUpperCase())}
              placeholder="e.g., LAX"
              maxLength={4}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 text-center text-lg font-semibold"
              disabled={loading}
            />
          </div>
        </div>

        <div>
          <label htmlFor="date" className="block text-sm font-medium text-gray-700 mb-1">
            Date
          </label>
          <input
            id="date"
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            max={new Date().toISOString().split('T')[0]}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
            disabled={loading}
          />
        </div>

        <button
          type="submit"
          disabled={loading || !from || !to}
          className="btn-primary w-full flex items-center justify-center gap-2"
        >
          {loading ? (
            <>
              <div className="spinner w-5 h-5 border-2 border-white/30 border-t-white rounded-full mr-2" />
              Searching...
            </>
          ) : (
            <>
              <Search className="w-5 h-5" />
              Search Flights
            </>
          )}
        </button>
      </form>

      <div className="text-xs text-gray-500 text-center space-y-1">
        <p>Enter airport codes (e.g., JFK, LAX, LHR)</p>
        <p>Search for flights on or before the selected date</p>
      </div>
    </div>
  );
}