# Which Bin?

Take a pic of a piece of trash and get told which of *your* bins it goes in.

Households and cities have different bins, so the app only suggests bins you actually have.
Tick them in a list, or take one photo of all your bins and the app ticks them for you.

## How it works

1. **Your bins.** Pick from recycling, paper-only, glass, compost, general trash and special drop-off,
   or take a pic of your bins and let the AI recognise them. Your choice is saved on your device.
2. **Add a photo.** Take or upload a photo of one item. It's shrunk in the browser before upload.
3. **Result.** The AI names the item and its material and ranks the bins. The app picks the best bin
   you have and explains why, with a prep tip like "rinse it first".
   - If the ideal bin isn't one of yours, it says so and suggests your next best one.
   - Batteries, electronics and hazardous waste are never sent to a household bin.
   - Change your bins after a result and the answer updates instantly, with no new AI call.

Recycling rules vary by city, so treat answers as general guidance.

## Run it on your computer

You need Python 3.10+ and a free Google Gemini API key.

1. Get a key at https://aistudio.google.com ("Get API key").
2. Set up the project:
   ```bash
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   cp .env.example .env
   ```
3. Open `.env` and put your key after `GEMINI_API_KEY=`. `.env` is git-ignored, so the key never
   ends up on GitHub.
4. Start it:
   ```bash
   python app.py
   ```
5. Open http://localhost:8000

No key yet? `WHICH_BIN_MOCK=1 python app.py` returns a fixed sample answer for every photo, so you
can try the layout. It does not look at your photo.

## Settings (`.env` or environment variables)

| Name | Default | What it does |
|---|---|---|
| `GEMINI_API_KEY` | (required) | Your Google AI Studio key |
| `GEMINI_MODEL` | `gemini-flash-lite-latest` | Model used for photos. Fast, usually 1–4 s per photo |
| `GEMINI_FALLBACK_MODEL` | `gemini-2.5-flash-lite` | Tried once if the main model is busy or fails |
| `MAX_REQUESTS_PER_HOUR` | `20` | Photos per visitor per hour, to stay inside the free quota |
| `PORT` | `8000` | Local port (macOS uses 5000 for AirPlay) |
| `WHICH_BIN_MOCK` | off | Set to `1` for fixed sample answers without calling Gemini |

The free Gemini tier has rate limits, and Google may use free-tier requests to improve its products.

## Put it online for free (Render)

1. Create a free account on https://render.com, click New > Web Service, and connect this repo.
2. Settings: Runtime Python, build command `pip install -r requirements.txt`,
   start command `gunicorn app:app`, instance type Free.
3. Under Environment, add `GEMINI_API_KEY` with your key.
4. Deploy. Free instances sleep when idle, so the first visit can take about a minute.

## Run it as a Claude artifact (no API key)

`static/index.html` also works as a published Claude artifact. There it asks Claude about the photo
using the viewer's own Claude plan instead of calling the Flask server. Publish the file as an
artifact with the `sample` capability and images turned on.

## Project layout

- `app.py` — Flask server: serves the page, `/api/identify` (one item) and `/api/detect-bins` (your bins)
- `static/index.html` — the whole front end: markup, styles and script
- The AI prompts live in both files (`PROMPT`, `BINS_PROMPT`). Keep them in sync when you edit one.

## Contributing

Issues and pull requests are welcome. Good first ideas: pick your city so answers follow local
rules, a history of sorted items, more languages, and nearby drop-off locations.

## License

[MIT](LICENSE)
