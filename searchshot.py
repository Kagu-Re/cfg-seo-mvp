import argparse
import re
import random
import asyncio
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote_plus, urlparse
from datetime import datetime

from playwright.async_api import async_playwright, TimeoutError as PWTimeoutError


@dataclass
class SearchResult:
    title: str
    url: str


def build_ddg_url(query: str, region: str, safe: str) -> str:
    # DuckDuckGo supports URL params like q (query), kl (region), kp (privacy/safe-search-ish)
    # See DDG URL parameter docs.
    q = quote_plus(query)
    # kp values vary; keep it user-controlled. region examples: us-en, sg-en, uk-en...
    return f"https://duckduckgo.com/?q={q}&kl={quote_plus(region)}&kp={quote_plus(safe)}"


def build_startpage_url(query: str) -> str:
    """Build Startpage search URL (privacy-focused, less bot detection)."""
    q = quote_plus(query)
    return f"https://www.startpage.com/sp/search?query={q}"


def build_bing_url(query: str, region: str = "en-US") -> str:
    """Build Bing search URL as fallback."""
    q = quote_plus(query)
    return f"https://www.bing.com/search?q={q}&setmkt={region}"


def sanitize_filename(s: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9._-]+", "_", s).strip("_")
    return s[:120] if len(s) > 120 else s


def pick_domain(url: str) -> str:
    try:
        return urlparse(url).netloc.replace("www.", "")
    except Exception:
        return ""


async def detect_error_page(page) -> tuple[bool, str]:
    """Check if page shows an error (captcha, rate limit, etc.). Returns (has_error, error_type)."""
    try:
        body_text = (await page.locator("body").inner_text()).lower()
        
        # DuckDuckGo error page detection
        error_indicators = [
            ("unexpected error", "unexpected_error"),
            ("please try again", "unexpected_error"),
            ("error persists", "unexpected_error"),
            ("email us", "unexpected_error"),  # Common in DDG error pages
            ("captcha", "captcha"),
            ("verify you're human", "captcha"),
            ("challenge", "captcha"),
            ("security check", "captcha"),
            ("i'm not a robot", "captcha"),
            ("rate limit", "rate_limit"),
            ("too many requests", "rate_limit"),
            ("access denied", "access_denied"),
            ("blocked", "blocked"),
        ]
        
        for indicator, error_type in error_indicators:
            if indicator in body_text:
                return True, error_type
        
        # Check for common captcha iframe/div selectors
        captcha_selectors = [
            "iframe[src*='captcha']",
            "iframe[src*='recaptcha']",
            "iframe[src*='hcaptcha']",
            "[data-callback*='captcha']",
            ".g-recaptcha",
        ]
        for selector in captcha_selectors:
            try:
                if await page.locator(selector).count() > 0:
                    return True, "captcha"
            except Exception:
                pass
        
    except Exception:
        pass
    
    return False, ""


async def detect_captcha(page) -> bool:
    """Check if page shows a captcha (backward compatibility)."""
    has_error, error_type = await detect_error_page(page)
    return has_error and error_type == "captcha"


async def extract_ddg_results(page, limit: int) -> list[SearchResult]:
    """
    Best-effort extraction. Screenshots are the primary artifact.
    We try a couple selector strategies and fall back gracefully.
    """
    results: list[SearchResult] = []

    # Strategy 1 (often works): result title links
    loc = page.locator("a[data-testid='result-title-a']")
    try:
        await loc.first.wait_for(timeout=10_000)
        count = await loc.count()
        for i in range(min(count, limit)):
            a = loc.nth(i)
            title = (await a.inner_text()).strip()
            url = (await a.get_attribute("href")) or ""
            if title and url.startswith("http"):
                results.append(SearchResult(title=title, url=url))
        if results:
            return results
    except PWTimeoutError:
        pass

    # Strategy 2: generic visible links (no guarantees, but better than nothing)
    links = page.get_by_role("link")
    try:
        await links.first.wait_for(timeout=10_000)
        count = await links.count()
        for i in range(min(count, 200)):  # scan a bit, then filter
            a = links.nth(i)
            url = (await a.get_attribute("href")) or ""
            title = (await a.inner_text()).strip()
            if not url.startswith("http"):
                continue
            domain = pick_domain(url)
            # Filter out DuckDuckGo internal links (often means captcha/error page)
            if not domain or "duckduckgo.com" in domain or "duck.ai" in domain:
                continue
            if title:
                results.append(SearchResult(title=title, url=url))
            if len(results) >= limit:
                break
    except PWTimeoutError:
        pass

    return results[:limit]


def render_cta_md(query: str, out_dir: Path, results: list[SearchResult], has_captcha: bool = False, has_error: bool = False, error_type: str = "", engine: str = "ddg") -> str:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = []
    lines.append(f"# CTA — Searchshot")
    lines.append("")
    lines.append(f"- **Time:** {ts}")
    lines.append(f"- **Query:** `{query}`")
    lines.append(f"- **Engine:** {engine.upper()}")
    if has_error:
        if has_captcha:
            lines.append(f"- **⚠️ WARNING:** Captcha detected! Check `serp.png` to verify.")
        else:
            lines.append(f"- **⚠️ WARNING:** Error detected ({error_type}). Check `serp.png` to verify.")
    lines.append(f"- **Artifacts:**")
    lines.append(f"  - `serp.png` (search results screenshot)")
    lines.append(f"  - `top1.png` (optional, if you used `--open-top1`)")  # might not exist
    lines.append("")
    lines.append("## Top results (best-effort)")
    if not results:
        lines.append("- (No links extracted reliably — use the screenshot as source of truth.)")
        if has_error:
            if has_captcha:
                lines.append("- **Note:** This may be due to a captcha. Try running with `--headful --wait-for-captcha` to solve manually.")
            else:
                lines.append(f"- **Note:** Error occurred ({error_type}). Try `--stealth --fallback` or use a different engine with `--engine startpage`.")
    else:
        for idx, r in enumerate(results, 1):
            lines.append(f"{idx}. **{r.title}**  \n   {r.url}")
    lines.append("")
    lines.append("## Next action (pick one)")
    if has_error:
        if has_captcha:
            lines.append("- **⚠️ CAPTCHA DETECTED:** Run with `--headful --wait-for-captcha` to solve manually, or try `--fallback`.")
        else:
            lines.append(f"- **⚠️ ERROR ({error_type}):** Try `--stealth --fallback` or switch engines with `--engine startpage`.")
    lines.append("- **A — Qualify fast:** open `serp.png`, pick 1–3 relevant targets, run again with `--open-top1` (or change which link you open).")
    lines.append("- **B — Lead gen:** pick one target and draft a 3-line message: *problem → proof → next step*.")
    lines.append("- **C — Research mode:** run 3 related queries (variants) and compare screenshots side-by-side before deciding.")
    lines.append("")
    lines.append("## Micro call-to-action (copy/paste)")
    lines.append("> If you want, drop the best target URL here and I'll turn it into: (1) a 30-sec audit, and (2) a short DM/email pitch.")
    return "\n".join(lines)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query", help="Search query")
    ap.add_argument("--out", default="out_searchshot", help="Output folder")
    ap.add_argument("--region", default="sg-en", help="DuckDuckGo region code (e.g., sg-en, us-en, uk-en)")
    ap.add_argument("--safe", default="-1", help="DuckDuckGo kp value (privacy/safe-search setting)")
    ap.add_argument("--headful", action="store_true", help="Show browser window (debug)")
    ap.add_argument("--open-top1", action="store_true", help="Click the first extracted result and screenshot it (1 extra navigation)")
    ap.add_argument("--limit", type=int, default=5, help="How many links to list in CTA")
    ap.add_argument("--wait-for-captcha", action="store_true", help="If captcha detected, wait for manual solving (requires --headful)")
    ap.add_argument("--stealth", action="store_true", help="Use stealth mode (randomized user agent, viewport, enhanced headers)")
    ap.add_argument("--fallback", action="store_true", help="If primary engine fails, try Startpage as fallback")
    ap.add_argument("--engine", choices=["ddg", "startpage", "bing"], default="ddg", help="Search engine to use (default: ddg)")
    args = ap.parse_args()

    if args.wait_for_captcha and not args.headful:
        print("ERROR: --wait-for-captcha requires --headful")
        return

    run_id = sanitize_filename(args.query) + "__" + datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = Path(args.out) / run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    # Set URL based on engine
    if args.engine == "startpage":
        url = build_startpage_url(args.query)
    elif args.engine == "bing":
        url = build_bing_url(args.query, args.region)
    else:
        url = build_ddg_url(args.query, args.region, args.safe)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=not args.headful)
        
        # Stealth mode: randomize viewport and user agent
        if args.stealth:
            viewports = [
                {"width": 1920, "height": 1080},
                {"width": 1366, "height": 768},
                {"width": 1440, "height": 900},
                {"width": 1536, "height": 864},
            ]
            user_agents = [
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            ]
            viewport = random.choice(viewports)
            user_agent = random.choice(user_agents)
        else:
            viewport = {"width": 1365, "height": 900}
            user_agent = None
        
        # Enhanced context options with realistic headers
        context_options = {
            "viewport": viewport,
            "locale": "en-US",
            "timezone_id": "America/New_York",
            "accept_downloads": True,
        }
        
        if user_agent:
            context_options["user_agent"] = user_agent
        
        # Add extra headers to look more like a real browser (best practice)
        extra_http_headers = {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0",
        }
        context_options["extra_http_headers"] = extra_http_headers
        
        context = await browser.new_context(**context_options)
        page = await context.new_page()
        
        # Disable webdriver detection (critical best practice for bot evasion)
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            window.chrome = {
                runtime: {}
            };
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
        """)

        # Add random delay to seem more human-like
        if args.stealth:
            await asyncio.sleep(random.uniform(0.5, 2.0))

        # Retry logic with exponential backoff (best practice)
        max_retries = 3
        retry_delay = 2.0
        has_error = False
        error_type = ""
        
        for attempt in range(max_retries):
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                
                # Wait a bit for page to fully load (simulate human reading time)
                await asyncio.sleep(random.uniform(2.0, 3.5) if args.stealth else 2.0)
                
                # Check for errors
                has_error, error_type = await detect_error_page(page)
                
                if has_error:
                    if error_type == "captcha":
                        print(f"⚠️  Captcha detected (attempt {attempt + 1}/{max_retries})!")
                        if args.wait_for_captcha:
                            print("Waiting for manual captcha solving... Press Enter when done.")
                            input()
                            # Re-check after manual solving
                            has_error, error_type = await detect_error_page(page)
                            if not has_error:
                                break
                        elif attempt < max_retries - 1:
                            wait_time = retry_delay * (2 ** attempt)
                            print(f"Waiting {wait_time:.1f}s before retry...")
                            await asyncio.sleep(wait_time)
                            continue
                        else:
                            print("Tip: Use --headful --wait-for-captcha to solve manually, or try --stealth --fallback")
                            break
                    elif error_type == "unexpected_error":
                        print(f"⚠️  Error page detected: {error_type} (attempt {attempt + 1}/{max_retries})")
                        if attempt < max_retries - 1:
                            wait_time = retry_delay * (2 ** attempt)
                            print(f"Waiting {wait_time:.1f}s before retry...")
                            await asyncio.sleep(wait_time)
                            continue
                        else:
                            # Try fallback engine if enabled
                            if args.fallback and args.engine == "ddg":
                                print("Trying fallback search engine (Startpage)...")
                                url = build_startpage_url(args.query)
                                args.engine = "startpage"
                                print(f"Switched to Startpage: {url}")
                                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                                await asyncio.sleep(random.uniform(1.5, 3.0))
                                has_error, error_type = await detect_error_page(page)
                                break
                            else:
                                print("Tip: Try with --fallback to use alternative search engines, or use --engine startpage")
                                break
                    else:
                        print(f"⚠️  Error detected: {error_type}")
                        break
                else:
                    # No error, success!
                    break
                    
            except Exception as e:
                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2 ** attempt)
                    print(f"⚠️  Error: {e} (attempt {attempt + 1}/{max_retries})")
                    print(f"Waiting {wait_time:.1f}s before retry...")
                    await asyncio.sleep(wait_time)
                else:
                    print(f"⚠️  Failed after {max_retries} attempts: {e}")
                    has_error = True
                    error_type = "network_error"
        
        has_captcha = has_error and error_type == "captcha"
        
        # Wait until "something result-ish" exists, then screenshot full page.
        try:
            await page.get_by_role("link").first.wait_for(timeout=10_000)
        except PWTimeoutError:
            pass

        await page.screenshot(path=str(out_dir / "serp.png"), full_page=True)

        results = await extract_ddg_results(page, limit=max(args.limit, 5))

        if args.open_top1 and results:
            await asyncio.sleep(random.uniform(0.5, 1.5) if args.stealth else 0.5)
            await page.goto(results[0].url, wait_until="domcontentloaded")
            await asyncio.sleep(random.uniform(1.0, 2.0) if args.stealth else 1.0)
            await page.screenshot(path=str(out_dir / "top1.png"), full_page=True)

        cta = render_cta_md(
            args.query, 
            out_dir, 
            results[: args.limit], 
            has_captcha=has_captcha,
            has_error=has_error,
            error_type=error_type,
            engine=args.engine
        )
        (out_dir / "cta.md").write_text(cta, encoding="utf-8")

        await context.close()
        await browser.close()

    print(f"Saved to: {out_dir}")
    if has_error:
        print(f"⚠️  Note: Error was detected ({error_type}). Check serp.png to verify results.")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())