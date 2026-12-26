# Public demo: Disruption Replay

## What the visitor does
A map and timeline of one replayed day. The visitor moves the clock, watches delays spread from flight to flight, and turns three proposed swaps on or off. The total delay updates for each choice, next to the no action result. A second view shows a saved weather outlook with its date.

## Data
A small slice of federal BTS records for one carrier and one day, with stored simulator results.

## Rules
1. The app is static and built with React and Vite. It makes no network call after load.
2. A visible line says that this is a demo with sample data.
3. The first screen shows a working case, not a landing page.
4. The app works at 360 pixels wide.

## Deploy
1. Run "npm run build" in demo and test the result.
2. Run "npx vercel login" and sign in to Manisha's Vercel account.
3. Run "npx vercel --cwd demo" for a preview.
4. After GO, run "npx vercel --cwd demo --prod".
