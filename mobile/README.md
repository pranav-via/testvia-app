# CodeLearn Mobile App

A standalone mobile coding learning app built with React Native and Expo.

## Quick Start

```bash
# Install dependencies
npm install

# Start development server
npx expo start

# Or run on specific platform
npx expo start --ios      # iOS Simulator
npx expo start --android  # Android Emulator
npx expo start --web      # Web browser
```

## Features

- **Project Management**: Create, rename, delete projects
- **Code Editor**: Syntax-highlighted editor (CodeMirror in WebView)
- **JavaScript Execution**: Run code on-device (offline)
- **File Management**: Multiple files per project
- **Dark/Light Theme**: Customizable appearance
- **Auto-save**: Changes are saved automatically

## Installation

Requires Node.js 20+. Use `.nvmrc` to install:
```bash
nvm use  # or nvm install
npm install -g expo-cli
```

## Development

```bash
# Start with cache clear if needed
npx expo start -- --clear

# Install iOS pods (macOS only)
npx pod-install

# Build for production
npx expo build:ios
npx expo build:android
```

## Project Structure

```
src/
├── screens/        # Screen components
├── components/     # Reusable UI components
├── services/       # Business logic (storage, runner)
├── navigation/     # Navigation setup
├── theme/          # Styling configuration
└── types/          # TypeScript type definitions
```