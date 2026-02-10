import { NextRequest, NextResponse } from 'next/server';
import { getFlightTrack } from '@/lib/flightProvider';

export const runtime = 'nodejs';
export const maxDuration = 30;

// Simple in-memory rate limiting
const rateLimit = new Map<string, { count: number; resetTime: number }>();
const RATE_LIMIT = 60; // requests per window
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

export async function GET(
  request: NextRequest,
  { params }: { params: { flightId: string } }
) {
  try {
    // Rate limiting
    const ip = request.headers.get('x-forwarded-for') || 'unknown';
    if (!checkRateLimit(ip)) {
      return NextResponse.json(
        { error: 'Rate limit exceeded. Please try again later.' },
        { status: 429 }
      );
    }

    const { flightId } = params;

    if (!flightId) {
      return NextResponse.json(
        { error: 'Flight ID is required' },
        { status: 400 }
      );
    }

    const track = await getFlightTrack(flightId);

    if (!track || track.length === 0) {
      return NextResponse.json(
        { error: 'Track data not available for this flight' },
        { status: 404 }
      );
    }

    return NextResponse.json({
      success: true,
      track,
      count: track.length,
    });
  } catch (error) {
    console.error('Get flight track error:', error);

    const errorMessage = error instanceof Error ? error.message : 'Failed to get flight track';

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