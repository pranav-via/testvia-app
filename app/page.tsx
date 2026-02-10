'use client';

import { useState, useEffect, useCallback } from 'react';
import { Plane, AlertCircle, RefreshCw, Menu } from 'lucide-react';
import { FlightSearchForm } from '@/components/FlightSearchForm';
import { FlightResultsList } from '@/components/FlightResultsList';
import { FlightDetailsCard } from '@/components/FlightDetailsCard';
import { FlightMap } from '@/components/FlightMap';
import { Flight, FlightSearchResult, FlightTrackPoint } from '@/types';

type ViewState = 'search' | 'results' | 'details';

export default function Home() {
  const [view, setView] = useState<ViewState>('search');
  const [selectedFlight, setSelectedFlight] = useState<Flight | null>(null);
  const [searchResults, setSearchResults] = useState<FlightSearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [trackData, setTrackData] = useState<FlightTrackPoint[] | null>(null);

  // Poll for updates when viewing an active flight
  useEffect(() => {
    if (!selectedFlight || selectedFlight.status !== 'active') {
      return;
    }

    const pollInterval = setInterval(async () => {
      try {
        const [flightResponse, trackResponse] = await Promise.all([
          fetch(`/api/flights/${selectedFlight.id}`),
          fetch(`/api/flights/${selectedFlight.id}/track`),
        ]);

        if (flightResponse.ok) {
          const flightData = await flightResponse.json();
          setSelectedFlight(flightData.flight);
        }

        if (trackResponse.ok) {
          const trackData = await trackResponse.json();
          setTrackData(trackData.track);
        }
      } catch (err) {
        console.error('Polling error:', err);
      }
    }, 30000); // Poll every 30 seconds

    return () => clearInterval(pollInterval);
  }, [selectedFlight]);

  const handleSearch = async (from: string, to: string, date: string) => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch('/api/flights/search', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ from, to, date }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to search flights');
      }

      if (data.success && data.results) {
        setSearchResults(data.results);
        setView('results');
      } else {
        setSearchResults([]);
        setView('results');
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'An error occurred';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleSelectFlight = async (flightId: string) => {
    setLoading(true);
    setError(null);

    try {
      const [flightResponse, trackResponse] = await Promise.all([
        fetch(`/api/flights/${flightId}`),
        fetch(`/api/flights/${flightId}/track`),
      ]);

      const flightData = await flightResponse.json();
      const trackData = await trackResponse.json();

      if (!flightResponse.ok) {
        throw new Error(flightData.error || 'Failed to load flight details');
      }

      if (flightData.success && flightData.flight) {
        setSelectedFlight(flightData.flight);
        setTrackData(trackData.success ? trackData.track : null);
        setView('details');
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'An error occurred';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleSearchAgain = () => {
    setView('search');
    setSearchResults([]);
    setSelectedFlight(null);
    setTrackData(null);
    setError(null);
  };

  const handleBackToResults = () => {
    setView('results');
    setSelectedFlight(null);
    setTrackData(null);
  };

  // Refresh current flight data
  const handleRefresh = async () => {
    if (!selectedFlight) return;

    setLoading(true);
    try {
      const [flightResponse, trackResponse] = await Promise.all([
        fetch(`/api/flights/${selectedFlight.id}`),
        fetch(`/api/flights/${selectedFlight.id}/track`),
      ]);

      const flightData = await flightResponse.json();
      const trackData = await trackResponse.json();

      if (flightData.success && flightData.flight) {
        setSelectedFlight(flightData.flight);
        setTrackData(trackData.success ? trackData.track : null);
      }
    } catch (err) {
      console.error('Refresh error:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100">
      {/* Header */}
      <header className="bg-white border-b border-gray-100 sticky top-0 z-50">
        <div className="max-w-4xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="bg-primary-500 text-white p-2 rounded-xl">
              <Plane className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-gray-900">Flight Tracker</h1>
              <p className="text-xs text-gray-500">Search by route</p>
            </div>
          </div>
          {view !== 'search' && (
            <button
              onClick={handleSearchAgain}
              className="text-sm text-primary-600 hover:text-primary-700 font-medium"
            >
              New Search
            </button>
          )}
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-4xl mx-auto p-4 pb-24">
        {/* Error Alert */}
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-xl flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
            <div className="flex-1">
              <p className="font-medium text-red-900">Error</p>
              <p className="text-sm text-red-700 mt-1">{error}</p>
            </div>
            <button
              onClick={() => setError(null)}
              className="text-red-600 hover:text-red-700"
            >
              ✕
            </button>
          </div>
        )}

        {/* Search View */}
        {view === 'search' && (
          <>
            <div className="mb-6">
              <FlightSearchForm onSearch={handleSearch} loading={loading} />
            </div>

            {/* Help Info */}
            <div className="bg-blue-50 border border-blue-200 rounded-xl p-4">
              <h3 className="font-semibold text-gray-900 mb-2 flex items-center gap-2">
                <Plane className="w-4 h-4 text-blue-600" />
                How to use Flight Tracker
              </h3>
              <ul className="text-sm text-gray-700 space-y-2">
                <li className="flex gap-2">
                  <span className="text-blue-600 font-semibold">1.</span>
                  Enter your departure and arrival airport codes (e.g., JFK, LAX, LHR, CDG)
                </li>
                <li className="flex gap-2">
                  <span className="text-blue-600 font-semibold">2.</span>
                  Select the date you want to search (defaults to today)
                </li>
                <li className="flex gap-2">
                  <span className="text-blue-600 font-semibold">3.</span>
                  Browse available flights and tap one to see details and live tracking
                </li>
                <li className="flex gap-2">
                  <span className="text-blue-600 font-semibold">4.</span>
                  View real-time position, speed, altitude, and flight progress on the map
                </li>
              </ul>
            </div>
          </>
        )}

        {/* Results View */}
        {view === 'results' && (
          <FlightResultsList
            results={searchResults}
            onSelectFlight={handleSelectFlight}
            onSearchAgain={handleSearchAgain}
          />
        )}

        {/* Details View */}
        {view === 'details' && selectedFlight && (
          <div className="space-y-6">
            {/* Navigation */}
            <div className="flex items-center gap-4">
              <button
                onClick={handleBackToResults}
                className="text-sm text-gray-600 hover:text-gray-900 flex items-center gap-1"
              >
                ← Back to results
              </button>
              {(selectedFlight.status === 'active' || selectedFlight.status === 'scheduled') && (
                <button
                  onClick={handleRefresh}
                  disabled={loading}
                  className="text-sm text-primary-600 hover:text-primary-700 flex items-center gap-1 disabled:opacity-50"
                >
                  <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
                  Refresh
                </button>
              )}
            </div>

            {/* Map */}
            <FlightMap flight={selectedFlight} track={trackData || undefined} />

            {/* Flight Details */}
            <FlightDetailsCard flight={selectedFlight} />
          </div>
        )}

        {/* Loading Overlay */}
        {loading && (
          <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl p-8 max-w-sm w-full text-center">
              <div className="spinner w-16 h-16 border-4 border-primary-200 border-t-primary-600 rounded-full mx-auto mb-4" />
              <h3 className="text-xl font-bold text-gray-900 mb-2">
                {view === 'search' ? 'Searching...' : 'Loading...'}
              </h3>
              <p className="text-gray-600">
                {view === 'search'
                  ? 'Finding flights for your route'
                  : 'Retrieving flight information'}
              </p>
            </div>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-100 py-4 px-4">
        <div className="max-w-4xl mx-auto text-center text-sm text-gray-500">
          Flight data provided by Aviationstack. Delays and cancellations may occur.
          <br />
          Position data may vary in accuracy and availability.
        </div>
      </footer>
    </div>
  );
}