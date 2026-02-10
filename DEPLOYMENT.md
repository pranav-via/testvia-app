# Deployment Guide

This document provides step-by-step instructions for deploying the Food Calorie Scanner to various platforms.

## Pre-Deployment Checklist

- [ ] API keys configured (OpenAI, USDA)
- [ ] App tested locally
- [ ] Environment variables documented
- [ ] Build successful locally (`npm run build`)
- [ ] Linting passes (`npm run lint`)

---

## Vercel (Recommended)

### Step 1: Push to GitHub

```bash
git add .
git commit -m "Initial commit"
git push origin main
```

### Step 2: Import to Vercel

1. Go to [vercel.com](https://vercel.com)
2. Click "Add New Project"
3. Import from GitHub
4. Select your repository

### Step 3: Configure Environment Variables

In Vercel project settings → Environment Variables:

```
OPENAI_API_KEY=sk-...
NUTRITION_API_KEY=your-usda-key
NUTRITION_API_URL=https://api.nal.usda.gov/fdc/v1
NEXT_PUBLIC_APP_URL=https://your-app.vercel.app
```

### Step 4: Deploy

Click "Deploy". Vercel will automatically:
- Install dependencies
- Build the Next.js app
- Deploy globally

### Step 5: Configure Domain (Optional)

1. Go to Settings → Domains
2. Add your custom domain
3. Update DNS as instructed

---

## Netlify

### Step 1: Configure Git

Same as Vercel, push to GitHub.

### Step 2: Connect Netlify to Git

1. Go to [netlify.com](https://netlify.com)
2. "Add new site" → "Import an existing project"
3. Select GitHub and your repo

### Step 3: Configure Build Settings

```
Build command: npm run build
Publish directory: .next
```

### Step 4: Add Environment Variables

Site settings → Environment variables:

```
OPENAI_API_KEY=sk-...
NUTRITION_API_KEY=your-usda-key
NUTRITION_API_URL=https://api.nal.usda.gov/fdc/v1
NEXT_PUBLIC_APP_URL=https://your-app.netlify.app
```

### Step 5: Deploy

Click "Deploy site"

---

## Render

### Step 1: Prepare Dockerfile (Optional)

Render supports various deployment methods. Web service is easiest.

### Step 2: Connect Git

1. Go to [render.com](https://render.com)
2. Click "New +" → "Web Service"
3. Select your GitHub repo

### Step 3: Configure

```
Branch: main
Runtime: Node.js
Build command: npm run build
Start command: npm start
```

### Step 4: Add Environment Variables

Add all environment variables in the Deploy settings.

### Step 5: Deploy

Click "Create Web Service"

---

## Railway

### Step 1: Push to GitHub

Same as above.

### Step 2: Connect Railway

1. Go to [railway.app](https://railway.app)
2. Click "New Project" → "Deploy from GitHub repo"
3. Select your repository

### Step 3: Add Environment Variables

In the Variables tab:

```
OPENAI_API_KEY=sk-...
NUTRITION_API_KEY=your-usda-key
NUTRITION_API_URL=https://api.nal.usda.gov/fdc/v1
NEXT_PUBLIC_APP_URL=https://your-app.railway.app
```

### Step 4: Deploy

Railway will auto-deploy on push.

---

## Docker Deployment

### Step 1: Create Dockerfile

```dockerfile
FROM node:18-alpine AS base

# Install dependencies only when needed
FROM base AS deps
RUN apk add --no-cache libc6-compat
WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm ci

# Rebuild the source code only when needed
FROM base AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .

ENV NEXT_TELEMETRY_DISABLED 1

RUN npm run build

# Production image, copy all the files and run next
FROM base AS runner
WORKDIR /app

ENV NODE_ENV production
ENV NEXT_TELEMETRY_DISABLED 1

RUN addgroup --system --uid 1001 nodejs
RUN adduser --system --uid 1001 nextjs

COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs

EXPOSE 3000

ENV PORT 3000

CMD ["node", "server.jseba"]
```

### Step 2: Update next.config.js

```javascript
const nextConfig = {
  output: 'standalone',
  // ... other config
};
```

### Step 3: Build and Run

```bash
docker build -t food-calorie-scanner .
docker run -p 3000:3000 \
  -e OPENAI_API_KEY=sk-... \
  -e NUTRITION_API_KEY=usda-key \
  food-calorie-scanner
```

### Step 4: Deploy to Container Registry

Push to Docker Hub, Google Container Registry, or AWS ECR, then deploy to:
- AWS ECS/Fargate
- Google Cloud Run
- Azure Container Apps

---

## Static Export (No Server Needed)

If you want to host on static hosting (GitHub Pages, CloudFront), you can use static export with a serverless function platform for the API.

### Update next.config.js

```javascript
const nextConfig = {
  output: 'export',
  images: {
    unoptimized: true,
  },
};
```

### Build Static Site

```bash
npm run build
```

Now deploy `/out` folder to static host.

### Deploy API to Serverless

Use the `/app/api/analyze/route.ts` on:
- Vercel Functions
- Netlify Functions
- AWS Lambda
- Cloudflare Workers

---

## Environment Configuration

### Production Environment Variables

```env
# OpenAI (required)
OPENAI_API_KEY=sk-prod-key-here

# USDA Nutrition API (required)
NUTRITION_API_KEY=prod-usda-key-here
NUTRITION_API_URL=https://api.nal.usda.gov/fdc/v1

# App config
NEXT_PUBLIC_APP_URL=https://your-app.com

# Optional: Analytics or monitoring
# SENTRY_DSN=your-sentry-dsn
# GOOGLE_ANALYTICS_ID=G-XXXXXXXXXX
```

### Staging/Dev Variables

Use separate keys for different environments:

```env
OPENAI_API_KEY=sk-dev-key-here
NEXT_PUBLIC_APP_URL=https://staging.your-app.com
```

---

## Monitoring & Analytics (Optional)

### Vercel Analytics

```typescript
// app/layout.tsx
import { Analytics } from '@vercel/analytics/react'

export default function RootLayout({ children }) {
  return (
    <html>
      <body>
        {children}
        <Analytics />
      </body>
    </html>
  )
}
```

### Error Tracking (Sentry)

```bash
npm install @sentry/nextjs
npx @sentry/wizard@latest -i nextjs
```

### Custom Logging

```typescript
// app/api/analyze/route.ts
console.log(`[ANALYZE] Processing image`, {
  timestamp: new Date().toISOString(),
  imageSize: imageBase64.length,
});
```

---

## Performance Optimization

### Edge Runtime

The API already uses runtime: 'edge' for faster response.

### Caching

Consider caching nutrition data:

```typescript
// lib/nutrition.ts
const cache = new Map();

export async function searchNutrition(query: string) {
  if (cache.has(query)) {
    return cache.get(query);
  }
  // ... fetch and cache
  cache.set(query, data);
}
```

### Image Optimization

Images are automatically compressed before sending to API.

---

## CI/CD

### GitHub Actions Example

```yaml
name: Deploy to Vercel

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Setup Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '18'
          cache: 'npm'

      - name: Install dependencies
        run: npm ci

      - name: Run tests
        run: npm test
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
          NUTRITION_API_KEY: ${{ secrets.NUTRITION_API_KEY }}

      - name: Build
        run: npm run build

      - name: Deploy to Vercel
        uses: amondnet/vercel-action@v25
        with:
          vercel-token: ${{ secrets.VERCEL_TOKEN }}
          vercel-org-id: ${{ secrets.ORG_ID }}
          vercel-project-id: ${{ secrets.PROJECT_ID }}
          vercel-args: '--prod'
```

---

## Security Best Practices

### 1. Never Commit API Keys

```gitignore
# .gitignore
.env.local
.env.production
.env.development
```

### 2. Use Environment Variables

Never hardcode keys in source code.

### 3. Rate Limiting

For production, consider adding rate limiting:

```typescript
// app/api/analyze/route.ts
const rateLimit = new Map(); // In-memory, use Redis for prod

export async function POST(request: NextRequest) {
  const ip = request.headers.get('x-forwarded-for');
  // Check rate limit...
}
```

### 4. CORS Protection

Already handled by Next.js, but verify in production.

### 5. Input Validation

Images are validated for size and format.

---

## Troubleshooting Deployment Issues

### Build Fails

```bash
# Check for syntax errors
npm run lint
npm run typecheck
```

### API Not Working

- Verify environment variables in platform dashboard
- Check logs for runtime errors
- Test locally with same env vars

### PWA Not Installing

- Ensure manifest.json is accessible: yourdomain.com/manifest.json
- Check HTTPS is enabled
- Verify icons exist

### Slow Performance

- Enable Edge runtime (already done)
- Consider CDN for static assets
- Optimize images before upload

---

## Post-Deployment Checklist

- [ ] App loads at domain
- [ ] Camera permission works
- [ ] Image upload works
- [ ] API analysis returns results
- [ ] PWA installs on mobile
- [ ] SSL certificate valid
- [ ] Environment variables set
- [ ] Error monitoring active (optional)
- [ ] Analytics working (optional)

---

## Scaling Considerations

As your app grows:

1. **Database**: Add user accounts, history tracking
2. **Caching**: Redis for nutrition data cache
3. **Queue**: Offload image processing to background job
4. **CDN**: Serve static assets globally
5. **Monitoring**: Set up alerts for API errors
6. **Rate Limiting**: Protect against abuse

---

## Support Resources

- [Next.js Deployment Docs](https://nextjs.org/docs/deployment)
- [Vercel Docs](https://vercel.com/docs)
- [OpenAI API Status](https://status.openai.com)
- [USDA API Docs](https://api.nal.usda.gov/fdc/docs)