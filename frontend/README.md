# Vue + Tailwind Frontend

This frontend is already scaffolded with Vue 3 + Vite + Tailwind CSS.

## Run

1. Install dependencies:

npm install

2. Start dev server:

npm run dev

3. Build production bundle:

npm run build

## API configuration

Default backend base URL is:

http://localhost:8000

You can override it with environment variable:

VITE_API_BASE_URL

## Main features implemented

- Click/drag image upload with local preview
- Start Detection button with loading state and upload progress
- Three-column result panel (Original / Mask / Overlay)
- Explainability panel rendered from backend JSON response
- Responsive layout for desktop and mobile
