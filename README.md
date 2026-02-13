# Historical Event Curation Framework

A neutral, educational static website framework for curating and presenting historical events with proper sourcing and citations.

## Features

- **Timeline View**: Chronological display of historical events with multimedia support
- **Jump Navigation**: Quick access to different page sections
- **Filtering**: Search events by keyword, filter by tags, and date range selection
- **Citation System**: Each event links to verified sources with a dedicated sources panel
- **Responsive Design**: Mobile-friendly layout that works on all screen sizes
- **Accessibility**: WCAG-compliant with proper ARIA labels and keyboard navigation
- **Static HTML/CSS**: No build process required, simple to deploy

## Project Structure

```
.
├── index.html          # Main page structure
├── styles.css          # Styling and responsive design
├── app.js              # Timeline rendering and filtering logic
├── data/
│   ├── timeline.json   # Event data (placeholder - add your content)
│   └── sources.json    # Bibliography sources (placeholder - add your content)
├── README.md           # This file
└── .gitignore         # Git ignore rules
```

## Running Locally

### Option 1: Direct File Open
Simply open `index.html` in your web browser. No server required.

### Option 2: Python Simple Server
```bash
python -m http.server 8000
```
Then visit http://localhost:8000

### Option 3: Node.js HTTP Server
```bash
npx http-server
```

### Option 4: PHP Built-in Server
```bash
php -S localhost:8000
```

## Adding Content

### Adding Events

Edit `data/timeline.json` to add historical events. Each event entry follows this schema:

```json
{
    "id": "unique-identifier",
    "date": "YYYY-MM-DD",
    "title": "Event Title",
    "summary": "Brief description of the event (2-4 sentences recommended)",
    "tags": ["tag1", "tag2"],
    "citations": ["source-id-1", "source-id-2"],
    "media": [
        {
            "type": "image",
            "url": "path/to/image.jpg",
            "alt": "Description for accessibility",
            "caption": "Optional caption text"
        }
    ]
}
```

### Adding Sources

Edit `data/sources.json` to add bibliography entries. Each source follows this schema:

```json
{
    "id": "source-id-1",
    "type": "book|article|report|website|video",
    "title": "Source Title",
    "author": "Author Name(s)",
    "publisher": "Publisher or Publication",
    "year": "YYYY",
    "url": "https://example.com (optional)",
    "accessed": "YYYY-MM-DD (for web sources)"
}
```

### Important Notes

1. **Source IDs**: Event `citations` arrays must contain IDs that exist in `sources.json`
2. **Date Format**: Use ISO 8601 format (YYYY-MM-DD) for dates
3. **Tags**: Tags become clickable filter chips
4. **Media**: Supported types are "image" and "video"
5. **Validation**: The app logs warnings to the console if citation IDs are missing

## Deployment

### GitHub Pages

1. Push this repository to GitHub
2. Go to repository Settings → Pages
3. Set source to "Deploy from a branch" and select `main` (or `master`) branch
4. Your site will be available at `https://username.github.io/repository-name/`

### Netlify

1. Push your repository to GitHub
2. Import to Netlify
3. Netlify will auto-detect it as a static site
4. Deploy

### Vercel

1. Push your repository to GitHub
2. Import to Vercel
3. Vercel will auto-detect it as a static site
4. Deploy

### Other Static Hosting

This framework works with any static hosting provider that serves HTML/CSS/JS files:
- AWS S3 + CloudFront
- Google Cloud Storage
- Azure Static Web Apps
- Surge.sh
- GitHub Pages (see above)

## Customization

### Styling

Edit `styles.css` to customize:
- Colors: Modify CSS variables in `:root`
- Typography: Change font families
- Layout: Adjust grid and spacing values
- Components: Modify card, button, and modal styles

### Functionality

Edit `app.js` to:
- Change default sort order
- Modify filter behavior
- Add new interaction features
- Adjust citation display

## Browser Support

- Chrome/Edge (latest)
- Firefox (latest)
- Safari (latest)
- Mobile browsers (iOS Safari, Chrome Mobile)

## Accessibility

This framework includes:
- Semantic HTML5 markup
- ARIA labels and roles
- Keyboard navigation support
- Screen reader friendly
- Focus indicators
- Skip link for keyboard users
- High contrast text

## Security

- Uses native browser `<dialog>` element for modals
- External links include `rel="noopener noreferrer"`
- Content is properly escaped to prevent XSS

## License

Educational Use Only

## Disclaimer

This is a neutral educational framework. It provides a structure for organizing historical events, sources, and citations. Users are responsible for ensuring:
- All content is accurate and well-sourced
- Claims are properly cited
- Multiple perspectives are represented where appropriate
- Content complies with applicable laws and regulations

Always verify claims against primary sources and consult diverse perspectives when studying historical events.