# Searchshot — SERP Screenshot Tool

Minimal workflow: type a query → get a SERP screenshot (and maybe 1 top-result screenshot) → produce a tiny "what next?" CTA.

## Installation

```bash
pip install playwright
playwright install chromium
```

Or install from requirements.txt:

```bash
pip install -r requirements.txt
playwright install chromium
```

## Usage

### Mode A: Zero-click (minimum navigation)

Takes a screenshot of search results:

```bash
python searchshot.py "chiang mai pet friendly condo rental" --region sg-en
```

### Mode B: One-click (open top result)

Takes a screenshot of search results + opens and screenshots the top result:

```bash
python searchshot.py "ac pro installation bangkok price" --open-top1 --region sg-en
```

### Handling Captchas

If you encounter captchas, try these approaches:

**Option 1: Stealth mode** (reduces detection risk):
```bash
python searchshot.py "your query" --stealth
```

**Option 2: Manual captcha solving** (if captcha appears):
```bash
python searchshot.py "your query" --headful --wait-for-captcha
```
This will open a browser window, detect the captcha, and wait for you to solve it manually before continuing.

**Option 3: Combined** (stealth + manual fallback):
```bash
python searchshot.py "your query" --stealth --headful --wait-for-captcha
```

**Option 4: Use alternative search engine** (bypass DuckDuckGo entirely):
```bash
python searchshot.py "your query" --engine startpage --stealth
```

**Option 5: Automatic fallback** (tries Startpage if DuckDuckGo fails):
```bash
python searchshot.py "your query" --stealth --fallback
```

## Options

- `query` (required): Search query string
- `--out`: Output folder (default: `out_searchshot`)
- `--region`: DuckDuckGo region code (default: `sg-en`, examples: `us-en`, `uk-en`)
- `--safe`: DuckDuckGo kp value for privacy/safe-search (default: `-1`)
- `--headful`: Show browser window (useful for debugging and manual captcha solving)
- `--open-top1`: Click the first extracted result and screenshot it
- `--limit`: How many links to list in CTA (default: 5)
- `--wait-for-captcha`: If captcha detected, wait for manual solving (requires `--headful`)
- `--stealth`: Use stealth mode with randomized user agent, viewport, enhanced headers, and webdriver hiding
- `--fallback`: If DuckDuckGo fails, automatically try Startpage as fallback
- `--engine`: Choose search engine - `ddg` (default), `startpage`, or `bing`

## Output

Each run creates a timestamped folder with:

- `serp.png` — Full-page screenshot of search results
- `top1.png` — Screenshot of top result page (if `--open-top1` is used)
- `cta.md` — Decision sheet with top results and next action suggestions

**Note:** The tool includes best practices for anti-bot detection:
- **Enhanced error detection**: Detects captchas, rate limits, and "unexpected error" pages
- **Retry logic**: Automatically retries with exponential backoff (2s, 4s, 8s delays)
- **Stealth mode**: Randomizes user agents, viewports, adds realistic headers, and hides webdriver detection
- **Fallback engines**: Can automatically switch to Startpage if DuckDuckGo fails
- **Better fingerprinting**: Includes proper Accept headers, Sec-Fetch headers, and browser-like properties

If an error is detected, the tool will:
- Print a warning message with error type
- Still take the screenshot (so you can see what happened)
- Mark it in the `cta.md` file with specific error type
- Suggest appropriate fixes (stealth mode, fallback, manual solving, etc.)

## Example Output Structure

```
out_searchshot/
└── chiang_mai_pet_friendly_condo_rental__20240101_123456/
    ├── serp.png
    ├── top1.png  (optional)
    └── cta.md
```

## Workflow

The tool follows a minimal navigation pattern:

1. Navigate to DuckDuckGo with query parameters
2. Wait for results to load
3. Take full-page screenshot
4. Extract top results (best-effort)
5. Optionally: click top result and screenshot it
6. Generate CTA.md with actionable next steps