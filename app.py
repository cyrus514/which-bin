import json
import os
import time
from collections import defaultdict, deque

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from werkzeug.middleware.proxy_fix import ProxyFix

load_dotenv()  # reads .env next to this file, if there is one

# --- Settings (change in .env or via environment variables) ---
API_KEY = os.environ.get("GEMINI_API_KEY")
MODEL = os.environ.get("GEMINI_MODEL") or "gemini-flash-lite-latest"  # fast; check AI Studio for other names
FALLBACK_MODEL = os.environ.get("GEMINI_FALLBACK_MODEL") or "gemini-2.5-flash-lite"  # used when MODEL is busy or down
MAX_REQUESTS_PER_HOUR = int(os.environ.get("MAX_REQUESTS_PER_HOUR", "20"))  # per visitor
MOCK = os.environ.get("WHICH_BIN_MOCK") == "1"  # fake answers, for trying the UI without a key
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
VALID_BINS = ["recycling", "paper", "glass", "compost", "landfill", "dropoff"]

app = Flask(__name__, static_folder="static")
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)  # real visitor IP behind Render/etc.
app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024  # 6 MB upload cap

client = None
if API_KEY and not MOCK:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=API_KEY)

hits = defaultdict(deque)  # ip -> timestamps of recent requests

# Keep this prompt in sync with PROMPT in static/index.html.
PROMPT = """You are a waste-sorting helper. Look at the attached photo and identify the single main item someone wants to throw away.
Reply with ONLY JSON, no markdown:
{"item":"short name","material":"what it is made of","ranked_bins":["best","next best"],"explanation":"one or two plain sentences","tip":"optional prep tip like rinse or remove cap, or empty string"}
ranked_bins must use only these ids, best first, ending with "landfill" as the last resort: recycling, paper, glass, compost, landfill, dropoff. Exception: batteries, electronics and hazardous waste get ["dropoff"] only, never landfill, because they are unsafe in household bins.
Bin meanings: recycling = mixed recycling (plastic bottles and tubs, metal cans, cardboard, cartons); paper = paper-only bin; glass = glass bottles and jars; compost = food scraps and food-soiled paper; landfill = general trash; dropoff = special drop-off (batteries, electronics, hazardous waste).
Rules: clean paper/cardboard -> paper then recycling. Glass bottles and jars -> glass then recycling. Food-soiled paper -> compost then landfill. Candy/chip wrappers, plastic film and multi-layer foil wrappers are usually landfill. Batteries and electronics -> dropoff. If unsure, say so honestly in the explanation instead of guessing. If no trash item is visible, set item to "Nothing recognised" and ranked_bins to ["landfill"]."""

MOCK_ANSWER = {
    "item": "Mock answer (not your photo)",
    "material": "Mock mode is on",
    "ranked_bins": ["recycling", "landfill"],
    "explanation": "WHICH_BIN_MOCK=1 returns this fixed answer without looking at the photo. Set GEMINI_API_KEY and turn mock mode off to scan for real.",
    "tip": "",
}

# Keep this prompt in sync with BINS_PROMPT in static/index.html.
BINS_PROMPT = """You are helping someone set up a waste-sorting app. The attached photo shows the bins they have at home (wheelie bins, kitchen caddies, crates or boxes).
List every bin you can see and say which type it is.
Reply with ONLY JSON, no markdown:
{"bins":[{"type":"bin id","looks_like":"short description, e.g. blue lid with a recycling sticker"}],"note":"one plain sentence about anything you were unsure of, or empty string"}
type must be one of: recycling, paper, glass, compost, landfill, dropoff.
recycling = mixed recycling (plastic, cans, cartons, cardboard); paper = paper-only bin; glass = glass bottles and jars; compost = food or garden waste; landfill = general trash; dropoff = a box or bag for batteries, electronics or hazardous waste.
Go by labels, stickers, symbols and what is inside first. Lid colors differ between cities, so only use color when nothing else tells you, and say so in the note. If no bins are visible, return an empty bins list and explain in the note."""

MOCK_BINS = {
    "bins": [
        {"type": "recycling", "looks_like": "Mock: yellow lid (mock mode, not your photo)"},
        {"type": "compost", "looks_like": "Mock: brown food caddy"},
        {"type": "landfill", "looks_like": "Mock: black lid"},
    ],
    "note": "Mock mode is on, so this is a fixed answer.",
}

# The page is written without <html>/<head> so it can also be published as a Claude artifact.
PAGE_HEAD = (
    '<!doctype html><html lang="en"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
    '<meta name="theme-color" content="#f7f4ee"></head><body>'
)


def too_many(ip):
    now = time.time()
    q = hits[ip]
    while q and now - q[0] > 3600:
        q.popleft()
    if len(q) >= MAX_REQUESTS_PER_HOUR:
        return True
    q.append(now)
    return False


@app.get("/")
def home():
    with open(os.path.join(app.static_folder, "index.html"), encoding="utf-8") as f:
        return PAGE_HEAD + f.read() + "</body></html>"


class PhotoError(Exception):
    def __init__(self, message, status):
        super().__init__(message)
        self.status = status


def ask_gemini(prompt, mock_answer):
    """Validate the uploaded photo, ask Gemini about it, and return the parsed JSON dict."""
    if client is None and not MOCK:
        raise PhotoError("Server is missing GEMINI_API_KEY.", 500)
    if too_many(request.remote_addr):
        raise PhotoError("Too many photos this hour. Try again later.", 429)

    f = request.files.get("photo")
    if not f or f.mimetype not in ALLOWED_TYPES:
        raise PhotoError("Please upload a JPEG, PNG or WebP photo.", 400)

    if MOCK:
        time.sleep(0.8)
        return mock_answer
    photo = types.Part.from_bytes(data=f.read(), mime_type=f.mimetype)
    for model in dict.fromkeys([MODEL, FALLBACK_MODEL]):  # try the backup once if the main model fails
        try:
            resp = client.models.generate_content(
                model=model,
                contents=[photo, prompt],
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            data = json.loads(resp.text)
            break
        except Exception as e:  # keep details in server logs, not in the browser
            app.logger.warning("Gemini call to %s failed: %s", model, e)
    else:
        raise PhotoError("The AI is busy or couldn't read that photo. Try again in a moment.", 502)
    # Gemini sometimes wraps the object in a list.
    if isinstance(data, list):
        data = next((d for d in data if isinstance(d, dict)), {"bins": data})
    return data if isinstance(data, dict) else {}


@app.errorhandler(PhotoError)
def photo_error(e):
    return jsonify(error=str(e)), e.status


@app.post("/api/identify")
def identify():
    data = ask_gemini(PROMPT, MOCK_ANSWER)
    ranked = [b for b in data.get("ranked_bins", []) if b in VALID_BINS] or ["landfill"]
    if ranked[0] == "dropoff":
        ranked = ["dropoff"]  # hazardous: never fall back to a household bin
    elif "landfill" not in ranked:
        ranked.append("landfill")
    return jsonify(
        item=str(data.get("item") or "Item")[:80],
        material=str(data.get("material") or "")[:80],
        ranked_bins=ranked,
        explanation=str(data.get("explanation") or "")[:400],
        tip=str(data.get("tip") or "")[:300],
    )


@app.post("/api/detect-bins")
def detect_bins():
    data = ask_gemini(BINS_PROMPT, MOCK_BINS)
    found, seen = [], []
    for entry in data.get("bins") or []:
        if not isinstance(entry, dict) or entry.get("type") not in VALID_BINS:
            continue
        if entry["type"] not in found:
            found.append(entry["type"])
        seen.append({"type": entry["type"], "looks_like": str(entry.get("looks_like") or "")[:80]})
    return jsonify(bins=found, seen=seen[:12], note=str(data.get("note") or "")[:300])


if __name__ == "__main__":
    app.run(debug=True, port=int(os.environ.get("PORT", "8000")))
