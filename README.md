# Food Calorie Scanner

A Progressive Web App (PWA) that lets users take photos of food and receive calorie estimates using AI.

## Features

- 📸 **Camera Support**: Take photos directly from your mobile device camera
- 🖼️ **Photo Upload**: Upload existing food photos from your gallery
- 🤖 **AI-Powered Recognition**: Uses OpenAI Vision (GPT-4o) to identify food items
- 🍎 **Calorie Estimation**: Fetches nutrition data from USDA FoodData Central API
- 📊 **Detailed Results**: Shows identified items, confidence scores, and per-item calories
- ⚡ **Assumptions Transparency**: Clearly displays estimates and data limitations
- 📱 **Mobile-First PWA**: Works as a standalone app on mobile devices

## Tech Stack

- **Frontend**: Next.js 14, React, TypeScript, Tailwind CSS
- **AI Vision**: OpenAI GPT-4o (Vision)
- **Nutrition Data**: USDA FoodData Central API
- **Icons**: Lucide React
- **Deployment**: Can be deployed to Vercel, Netlify, or any Node.js host

## Setup Instructions

### Prerequisites

- Node.js 18+ installed
- npm, yarn, or pnpm package manager

### 1. Install Dependencies

```bash
npm install
# or
yarn install
# or
pnpm install
```

### 2. Set Up Environment Variables

Copy `.env.example` to `.env.local`:

```bash
cp .env.example .env.local
```

Then add your API keys to `.env.local`:

```env
# OpenAI API Key - Get one from https://platform.openai.com
OPENAI_API_KEY=sk-your-openai-api-key-here

# USDA FoodData Central API Key - Get one from https://api.nal.usda.gov/fdc/
NUTRITION_API_KEY=your-usda-api-key-here
NUTRITION_API_URL=https://api.nal.usda.gov/fdc/v1

# App URL
NEXT_PUBLIC_APP_URL=http://localhost:3000
```

#### Getting API Keys

**OpenAI API:**
1. Go to https://platform.openai.com
2. Create an account or sign in
3. Navigate to API Keys section
4. Create a new key (requires account credit)

**USDA FoodData Central API:**
1. Go to https://api.nal.usda.gov/fdc/
2. Click "Request API Key"
3. Fill out the form (free for personal use)
4. You'll receive your key via email

### 3. Run the Development Server

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
```

The app will be available at http://localhost:3000

### 4. Build for Production

```bash
npm run build
npm start
```

## PWA Installation

On mobile devices (Android Chrome or iOS Safari):

1. Open the app in your browser
2. Tap the "Share" or "Add to Home Screen" option
3. The app will be added to your home screen and work as a standalone app

## Project Structure

```
food-calorie-pwa/
├── app/
│   ├── api/
│   │   └── analyze/
│   │       └── route.ts          # API endpoint for food analysis
│   ├── layout.tsx                 # Root layout with PWA meta tags
│   ├── page.tsx                   # Main UI component
│   └── globals.css                # Global styles
├── lib/
│   ├── openai.ts                  # OpenAI Vision integration
│   └── nutrition.ts               # Nutrition API & fallback data
├── types/
│   └── index.ts                   # TypeScript type definitions
├── public/
│   ├── manifest.json              # PWA manifest
│   ├── icon-192.png              # App icon (192x192)
│   └── icon-512.png              # App icon (512x512)
└── package.json
```

## How It Works

1. **Image Capture**: User takes a photo or uploads an image
2. **Image Compression**: Image is compressed for efficient processing
3. **Food Recognition**: OpenAI Vision API identifies food items in the image
4. **Nutrition Lookup**: For each identified food, query USDA nutrition database
5. **Calorie Calculation**: Estimate total calories based on recognized items
6. **Result Display**: Show detailed breakdown with confidence scores

## API Endpoints

### POST /api/analyze

Analyzes a food image and returns calorie estimates.

**Request body:**
```json
{
  "imageBase64": "data:image/jpeg;base64,/9j/4AAQSkZJR..."
}
```

**Response:**
```json
{
  "items": [
    {
      "name": "grilled chicken breast",
      "calories": 165,
      "confidence": 0.92,
      "servingSize": "100g"
    }
  ],
  "totalCalories": 350,
  "assumptions": [
    "Using grilled chicken breast data from nutrition database (serving: 100g)",
    "Calorie estimates may vary based on actual portion sizes..."
  ]
}
```

## Customization

### Switch Nutrition API

Edit `lib/nutrition.ts` to implement a different nutrition provider like:

- **Nutritionix API**: More food data, requires paid plan
- **Edamam API**: Good recipe and nutrition data
- **FatSecret API**: Restaurant and packaged food data

### Adjust OpenAI Model

Edit `lib/openai.ts` to use:
- `gpt-4o` (current) - Best vision capabilities, higher cost
- `gpt-4-turbo` - Good vision, lower cost
- `gpt-4-vision-preview` - Legacy vision model

### Styling

Customize the app appearance in:
- `tailwind.config.ts` - Theme colors and fonts
- `app/globals.css` - Global styles and animations
- `app/page.tsx` - Component-specific styles

## Limitations & Disclaimers

- **Estimates Only**: Calorie counts are estimates, not exact measurements
- **Portion Assumptions**: Uses standard serving sizes unless AI detects portions
- **Recipe Variations**: Same dish name can have different calorie counts based on preparation
- **Not Medical Advice**: This app is for informational purposes only, not for medical use
- **API Costs**: OpenAI API charges per request; monitor usage

## Troubleshooting

### Camera Not Working
- Ensure HTTPS is enabled (required for camera access)
- Check browser permissions
- Try using photo upload as an alternative

### Analysis Failing
- Verify API keys are correct in `.env.local`
- Check OpenAI API credit balance
- Check USDA API quota (500 requests/day for free tier)
- Ensure image size is under 10MB

### Slow Response
- OpenAI Vision can take 5-10 seconds
- Network latency affects response time
- Consider using smaller images

## Deployment

### Vercel (Recommended)

1. Push code to GitHub
2. Import project in Vercel
3. Add environment variables in project settings
4. Deploy

### Other Platforms

Works on any platform that supports Next.js:
- Netlify
- Railway
- Render
- Digital Ocean App Platform
- AWS Amplify

## Environment Variables for Production

Add these in your hosting platform's environment section:

```
OPENAI_API_KEY=sk-live-key-here
NUTRITION_API_KEY=production-key-here
NUTRITION_API_URL=https://api.nal.usda.gov/fdc/v1
NEXT_PUBLIC_APP_URL=https://your-app-url.com
```

## License

MIT License - Feel free to use for personal or commercial projects.

## Contributing

Contributions welcome! Areas for improvement:
- Add more nutrition data sources
- Implement offline fallback database
- Add portion size selection UI
- Support for multiple languages
- History of scanned meals
- Daily calorie tracking

## Support

For issues or questions:
- Check the troubleshooting section
- Review API documentation for OpenAI and USDA
- Open an issue on GitHub

---

Built with ❤️ using Next.js, OpenAI, and USDA FoodData Central