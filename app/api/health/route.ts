import { NextResponse } from 'next/server';

export const runtime = 'nodejs';

export async function GET() {
  return NextResponse.json({
    status: 'healthy',
    timestamp: new Date().toISOString(),
    services: {
      flightProvider: !!process.env.AVIATIONSTACK_API_KEY,
    },
  });
}