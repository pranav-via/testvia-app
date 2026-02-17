# Implementation Notes - CodeLearn Mobile App

## Architecture Decisions

### 1. WebView-Based Editor
**Decision**: Use CodeMirror 6 in a WebView rather than a native React Native editor
**Rationale**:
- CodeMirror provides robust syntax highlighting and editor features
- More stable and feature-complete than pure JS native alternatives
- Easy message bridge with React Native
- Synchronous updates handled via debounced messages

**Trade-offs**:
- Requires internet connection for CDN load (initial)
- Slight performance overhead vs native
- CDN dependency

### 2. Storage Strategy
**Decision**: Hybrid approach using AsyncStorage + FileSystem
**Rationale**:
- AsyncStorage for metadata (fast, easy queries)
- FileSystem for actual file contents (efficient for large files)
- Separation allows efficient project listing without loading all files

**Implementation**:
```
AsyncStorage: Project list, file metadata, settings
FileSystem:    /projects/{projectId}/{filename}
```

### 3. Navigation Structure
**Decision**: Bottom tabs + stack navigation
**Rationale**:
- Bottom tabs for primary screens (Projects, Editor, Run, Settings)
- Stack navigation for accessing Editor/Run from projects
- Follows mobile UX conventions

### 4. JavaScript Execution
**Decision**: Use `eval()` with console override for MVP
**Rationale**:
- Simple, built-in, no additional dependencies
- Async wrapper supports await
- Console capture via method override
- Timeout for safety

**Future Enhancements**:
- QuickJS emscripten for better isolation
- Pyodide for Python support
- TypeScript transpilation

## Known Issues & Limitations

### MVP Limitations
1. **JavaScript only**: Python/TypeScript not yet executable
2. **CDN dependency**: CodeMirror loaded from cdnjs
3. **5-second timeout**: Safety measure but may limit complex code
4. **No debugging**: Only console output available
5. **No autocomplete**: Basic syntax highlighting only

### Technical Debt
- Runner could use Web Workers for non-blocking execution
- File rename doesn't handle path collisions
- Settings integration with Editor not fully implemented
- Theme colors hard-coded in some components

### Performance Considerations
- WebView may have memory overhead
- AsyncStorage not optimized for large datasets
- No code splitting/loading optimization

## Testing Recommendations

### Manual Testing Checklist
- [ ] Create project with valid name
- [ ] Create project with empty name (should fail gracefully)
- [ ] Rename project
- [ ] Delete project
- [ ] Create multiple files in project
- [ ] Delete files (except last one)
- [ ] Switch between files
- [ ] Auto-save indicator behavior
- [ ] Run simple console.log
- [ ] Run code with errors
- [ ] Run code with long execution
- [ ] Theme toggle persists
- [ ] Font size adjusts correctly
- [ ] Word wrap toggle works

### Device Testing
- [ ] iOS device (Expo Go)
- [ ] Android device (Expo Go)
- [ ] iOS Simulator
- [ ] Android Emulator
- [ ] Web browser

## Future Enhancement Roadmap

### Phase 2 - Enhanced Editor
- [ ] Local CodeMirror bundle (no CDN)
- [ ] Code autocomplete
- [ ] Multi-file tabs
- [ ] Find and replace
- [ ] Undo/redo history
- [ ] Line numbers toggle
- [ ] Minimap

### Phase 3 - More Languages
- [ ] Python via Pyodide (WASM)
- [ ] TypeScript transpilation
- [ ] HTML/CSS preview
- [ ] Basic C/C++ via QuickJS

### Phase 4 - Cloud Features
- [ ] Cloud code execution (remote sandbox)
- [ ] Project sync to cloud
- [ ] Share projects via link
- [ ] Export/Import ZIP

### Phase 5 - Learning Features
- [ ] Built-in tutorials
- [ ] Coding challenges
- [ ] Progress tracking
- [ ] Hints and solutions
- [ ] Code templates

### Phase 6 - Advanced Features
- [ ] Git integration
- [ ] Package manager (npm)
- [ ] Multiple themes
- [ ] Custom keyboard shortcuts
- [ ] Split view editing

## File Organization

```
mobile/
├── assets/           # Expo assets (icons, splash screens)
├── src/
│   ├── App.tsx                       # Entry point
│   ├── components/
│   │   └── CodeEditorWebView.tsx     # Editor component
│   ├── navigation/
│   │   └── index.tsx                 # Navigation setup
│   ├── screens/
│   │   ├── ProjectsScreen.tsx        # Project list
│   │   ├── EditorScreen.tsx          # Code editing
│   │   ├── RunScreen.tsx             # Code execution
│   │   └── SettingsScreen.tsx        # App settings
│   ├── services/
│   │   ├── projectStore.ts           # Project persistence
│   │   └── runner.ts                 # Code execution
│   ├── theme/
│   │   └── index.ts                  # Styling constants
│   └── types/
│       └── index.ts                  # TypeScript definitions
├── app.json          # Expo configuration
├── package.json      # Dependencies
├── tsconfig.json     # TypeScript config
└── babel.config.js   # Babel config
```

## Key Dependencies

### Core
- `expo` (~51.0.0) - Expo SDK
- `react` (18.2.0) - React core
- `react-native` (0.74.5) - React Native framework

### Navigation
- `@react-navigation/native` - Navigation core
- `@react-navigation/bottom-tabs` - Tab navigation
- `@react-navigation/native-stack` - Stack navigation

### Storage & UI
- `@react-native-async-storage/async-storage` - Key-value storage
- `expo-file-system` - File system operations
- `react-native-webview` - WebView for editor
- `@expo/vector-icons` - Icon library

## Environment Variables

Currently no environment variables required. May need:
- `API_ENDPOINT` - For future cloud execution
- `ANALYTICS_KEY` - For usage tracking
- `STORAGE_BUCKET` - For cloud sync

## Build & Deployment

### Development
```bash
npm install
npx expo start
```

### Production Build
```bash
# iOS
eas build --platform ios

# Android
eas build --platform android

# Both
eas build --platform all
```

### Deployment
- **TestFlight**: iOS beta distribution
- **Google Play**: Android production
- **Expo Go**: Development testing

## Security Considerations

### Current Implementation
- Code executed in same process via `eval()`
- No sandboxing/isolation
- 5-second timeout limits infinite loops

### Recommended Hardening
1. Use Web Workers for isolation
2. Implement memory limits
3. Add code validation before execution
4. Rate limit execution requests
5. Sanitize console output for XSS

## Performance Metrics

Target performance:
- App startup: < 2s
- Project load: < 500ms
- File switch: < 300ms
- Code save: < 100ms
- Execution: Varies (5s max timeout)