# Which Bin?

**Take a pic of a piece of trash and find out which of *your* bins it goes in.**

Every household and city has different bins, so a generic "this is recyclable" answer often doesn't
help. Which Bin? only suggests bins you actually have. Tick them in a list, or take one photo of all
your bins and the app ticks them for you.

It's free, needs no account, and works one-handed on a phone.

![Which Bin? on a computer, with a result for a sheet of crumpled paper](docs/screenshots/result-fallback.png)

## Contents

- [Features](#features)
- [How it works](#how-it-works)
- [Examples](#examples)
- [Run it on your computer](#run-it-on-your-computer)
- [Settings](#settings)
- [Put it online for free](#put-it-online-for-free-render)
- [Run it as a Claude artifact](#run-it-as-a-claude-artifact-no-api-key)
- [API](#api)
- [Project layout](#project-layout)
- [Contributing](#contributing)

## Features

| | |
|---|---|
| **Only your bins** | Choose from six bin types: recycling, paper-only, glass, compost, general trash and special drop-off. Answers only use the ones you have. |
| **Take a pic of your bins** | One photo of your bins and the AI ticks them for you, going by labels, stickers and symbols first and lid color last. You can fix anything by hand. |
| **Take a pic of your trash** | Take or upload a photo of one item. You get its name, what it's made of, the bin to use, why, and a prep tip like "rinse it" or "remove the cap". |
| **Next-best bin** | If the ideal bin isn't one of yours, it says so and tells you which of your bins to use instead. |
| **Hazard safety** | Batteries, electronics and chemicals are never sent to a household bin. You're told to take them to a drop-off point. |
| **Instant updates** | Change your bins after a result and the answer updates straight away, with no new photo and no new AI call. |
| **Remembers your bins** | Your bin list is saved in your browser, so you only set it up once. |
| **Honest when unsure** | If there's no trash in the photo it says "Nothing recognised" instead of guessing, and the AI is told to say when it isn't sure. |
| **Phone first** | Big tap targets, a camera-friendly photo button, light and dark mode. Photos are shrunk to 1024 px in the browser before upload, so it's quick on mobile data. |
| **Free to run** | Uses Google Gemini's free tier, with a per-visitor hourly limit so the free quota isn't used up. If the main model is busy it retries once with a backup model. |

## How it works

The page has three steps, top to bottom on a phone and in two columns on a computer.

### 1. Your bins

Tick the bins you have, or press **Take a pic of your bins**. The photo goes to the AI, which names
each bin it sees and what it looked like. Matching bins get ticked and marked "seen in your photo".
Identical bins are grouped, so four blue bins show as one line.

![Bins ticked from a photo of four blue wheelie bins](docs/screenshots/bins-from-photo.png)

Lid colors mean different things in different cities, so the AI goes by labels, stickers, symbols and
what's inside first. It only uses color when nothing else helps, and says so in a note. If it finds no
bins, your list stays as it was.

### 2. Add a photo

Take or choose a photo of one item. The browser shrinks it to at most 1024 px and sends it to the
server, which asks Gemini to:

- name the item and its material
- rank the six bin types from best to worst, ending with general trash as the last resort
- explain the choice in one or two plain sentences
- add a short prep tip, if there is one

### 3. Result

The app compares the AI's ranking with your bins and picks the best one you have. The result is drawn
as a bin, with a lid in that bin's color on top.

```mermaid
flowchart TD
    A[AI ranks the bins, best first] --> B{Nothing in the photo?}
    B -- yes --> N[Nothing recognised: try a closer photo]
    B -- no --> C{Is the best bin one of yours?}
    C -- yes --> G[Green: Put it in that bin]
    C -- no --> H{Hazardous item?}
    H -- yes --> W[Amber: never in a household bin, take it to a drop-off point]
    H -- no --> D{Do you have any bin from the list?}
    D -- yes --> F[Green: use your next-best bin, and where it ideally goes]
    D -- no --> X[Amber: none of your bins fit, tick more or find a drop-off]
```

| It fits one of your bins | It's hazardous and you have no drop-off |
|---|---|
| ![Result card saying put it in the paper-only bin](docs/screenshots/result-best.png) | ![Result card warning not to put a battery in any household bin](docs/screenshots/result-hazard.png) |

Change your bins at any time and the result updates on the spot. In the paper example above, ticking
**Paper-only bin** switched the answer from Recycling to Paper-only bin without a new AI call.

<img src="docs/screenshots/phone-dark.png" alt="A battery result on a phone in dark mode" width="320">

## Examples

Real answers from the app with Gemini, using bins **Recycling** and **General trash** ticked. Each took
about 1 to 4.5 seconds.

| Photo | Item it saw | AI ranking | What you're told |
|---|---|---|---|
| Plastic water bottle | plastic water bottle | Recycling → trash | Put it in Recycling. Tip: rinse it and remove the cap |
| Drink cans | aluminum cans | Recycling → trash | Put it in Recycling. Tip: make sure they're empty |
| Crumpled paper | paper | Paper → Recycling → trash | Ideally paper-only bin, but you don't have one, so use Recycling |
| Pizza boxes | pizza boxes | Paper → Compost → trash | Ideally paper-only bin, so use General trash (tick Compost or Paper to change it) |
| Banana peel | banana peel | Compost → trash | Ideally compost, but you don't have one, so use General trash |
| Chip bag | chip bag (plastic-foil) | Trash | Put it in General trash: foil-lined bags can't be recycled |
| AA battery | alkaline battery | Drop-off only | None of your bins fit. Don't put this in any household bin |
| Shop shelf of cookie jars | Nothing recognised | | Try a closer photo of one item |

And with **Take a pic of your bins**:

| Photo | What it found |
|---|---|
| Four blue wheelie bins on a street | 4 × blue wheelie bin: Recycling, noting it guessed from the color because there were no labels |
| A banana peel (no bins) | No bins found, so the list is left unchanged |

Recycling rules vary by city, so treat answers as general guidance and check your council's list if
in doubt.

## Run it on your computer

You need Python 3.10 or newer and a free Google Gemini API key.

1. Get a key at https://aistudio.google.com ("Get API key").
2. Set up the project:
   ```bash
   git clone https://github.com/cyrus514/which-bin.git
   cd which-bin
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

## Settings

Put these in `.env` or set them as environment variables.

| Name | Default | What it does |
|---|---|---|
| `GEMINI_API_KEY` | (required) | Your Google AI Studio key |
| `GEMINI_MODEL` | `gemini-flash-lite-latest` | Model used for photos. Fast, usually 1–4 s per photo |
| `GEMINI_FALLBACK_MODEL` | `gemini-2.5-flash-lite` | Tried once if the main model is busy or fails |
| `MAX_REQUESTS_PER_HOUR` | `20` | Photos per visitor per hour, to stay inside the free quota |
| `PORT` | `8000` | Local port. macOS uses 5000 for AirPlay |
| `WHICH_BIN_MOCK` | off | Set to `1` for fixed sample answers without calling Gemini |

The free Gemini tier has rate limits, and Google may use free-tier requests to improve its products.
Uploads are limited to 6 MB and JPEG, PNG or WebP.

## Put it online for free (Render)

1. Create a free account on https://render.com, click **New > Web Service**, and connect this repo.
2. Settings: runtime **Python**, build command `pip install -r requirements.txt`,
   start command `gunicorn app:app`, instance type **Free**.
3. Under **Environment**, add `GEMINI_API_KEY` with your key.
4. Deploy. Free instances sleep when idle, so the first visit can take about a minute.

## Run it as a Claude artifact (no API key)

`static/index.html` also works as a published Claude artifact. There it asks Claude about the photo
using the viewer's own Claude plan instead of calling the Flask server, so no API key is needed.
Publish the file as an artifact with the `sample` capability and images turned on.

## API

The server has two endpoints. Both take a `multipart/form-data` upload with one field, `photo`.

**`POST /api/identify`** — one item

```bash
curl -F photo=@bottle.jpg http://localhost:8000/api/identify
```
```json
{
  "item": "plastic water bottle",
  "material": "plastic",
  "ranked_bins": ["recycling", "landfill"],
  "explanation": "Plastic water bottles are widely accepted in mixed recycling.",
  "tip": "Rinse and remove the cap before recycling."
}
```

**`POST /api/detect-bins`** — a photo of your bins

```bash
curl -F photo=@my-bins.jpg http://localhost:8000/api/detect-bins
```
```json
{
  "bins": ["recycling"],
  "seen": [{ "type": "recycling", "looks_like": "blue wheelie bin" }],
  "note": "No labels visible, so this is based on the blue color."
}
```

Bin ids are `recycling`, `paper`, `glass`, `compost`, `landfill` (general trash) and `dropoff`.
Errors come back as `{"error": "..."}` with status 400 (bad file), 429 (hourly limit) or 502 (AI busy).

## Project layout

```
app.py              Flask server: the page, /api/identify, /api/detect-bins, rate limit, Gemini calls
static/index.html   The whole front end: markup, styles and script in one file
.env.example        Settings template; copy to .env
docs/screenshots/   Images used in this README
```

The AI prompts live in both files (`PROMPT` and `BINS_PROMPT`), because the page sends them itself
when it runs as a Claude artifact. Keep them in sync when you edit one.

## Contributing

Issues and pull requests are welcome. Good next steps:

- Pick your city so answers follow local rules
- A history of items you've sorted
- More languages
- Nearby drop-off locations for batteries and electronics

## Support

If Which Bin? helps you, you can [buy me a coffee](https://buymeacoffee.com/cyrus_514).

## Credits

Example photos in the screenshots, from Wikimedia Commons:
- [Crumpled olive green paper](https://commons.wikimedia.org/wiki/File:Crumpled_olive_green_paper.jpg), public domain
- [AA VARTA battery](https://commons.wikimedia.org/wiki/File:AA_VARTA_battery-side_PNr%C2%B00782.jpg), CC BY-SA 4.0
- [Wheelie bins, Victoria Road, Bangor](https://commons.wikimedia.org/wiki/File:Wheelie_bins,_Victoria_Road,_Bangor_-_geograph.org.uk_-_884639.jpg), geograph.org.uk, CC BY-SA 2.0

The screenshots that contain these photos are shared under the same licenses.

## License

Code: [MIT](LICENSE)
