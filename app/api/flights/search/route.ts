import { NextRequest, NextResponse } from 'next/server';
import { searchFlights } from '@/lib/flightProvider';
import { FlightSearchRequest, ErrorResponse } from '@/types';

export const runtime = 'nodejs';
export const maxDuration = 30;

// Simple in-memory rate limiting
const rateLimit = new Map<string, { count: number; resetTime: number }>();
const RATE_LIMIT = 30; // requests per window
const RATE_WINDOW = 60000; // 1 minute

function checkRateLimit(ip: string): boolean {
  const now = Date.now();
  const record = rateLimit.get(ip);

  if (!record || now > record.resetTime) {
    rateLimit.set(ip, { count: 1, resetTime: now + RATE_WINDOW });
    return true;
  }

  if (record.count >= RATE_LIMIT) {
    return false;
  }

  record.count++;
  return true;
}

export async function POST(request: NextRequest) {
  try {
    // Rate limiting
    const ip = request.headers.get('x-forwarded-for') || 'unknown';
    if (!checkRateLimit(ip)) {
      return NextResponse.json(
        { error: 'Rate limit exceeded. Please try again later.' },
        { status: 429 }
      );
    }

    const body: FlightSearchRequest = await request.json();

    // Validate request
    if (!body.from && !body.to && !body.flightNumber) {
      return NextResponse.json(
        {
          error: 'Missing required parameters',
          details: 'At least one of "from", "to", or "flightNumber" is required',
        },
        { status: 400 }
      );
    }

    // Validate airport codes if provided
    if (body.from && !/^[A-Za-z]{3,4}$/.test(body.from)) {
      return NextResponse.json(
        { error: 'Invalid airport code for "from"' },
        { status: 400 }
      );
    }

    if (body.to && !/^[A-Za-z]{3,4}$/.test(body.to)) {
      return NextResponse.json(
        { error: 'Invalid airport code for "to"' },
        { status: 400 }
      );
    }

    // Validate date format if provided
    if (body.date) {
      const dateRegex = /^\d{4}-\d{2}-\d{2}$/;
      if (!dateRegex.test(body.date)) {
        return NextResponse.json(
          { error: 'Invalid date format. Use YYYY-MM-DD' },
          { status: 400 }
        );
      }

      const parsedDate = new Date(body.date);
      if (isNaN(parsedDate.getTime())) {
        return NextResponse.json(
          { error: 'Invalid date' },
          { status: 400 }
        );
      }
    }

    const results = await searchFlights(body);

    return NextResponse.json({
      success: true,
      results,
      count: results.length,
    });
  } catch (error) {
    console.error('Flight search error:', error);

    const errorMessage = error instanceof Error ? error.message : 'Failed to search flights';

    // Check if it's an API configuration error
    if (errorMessage.includes('API_KEY')) {
      return NextResponse.json(
        {
          error: 'Service configuration error',
          details: 'Flight data provider is not configured. Please contact the administrator.',
        },
        { status: 503 }
      );
    }

    return NextResponse.json(
      { error: errorMessage },
      { status: 500 }
    );
  }
}