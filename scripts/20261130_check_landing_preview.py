"""Render and exercise the offline preview in Edge. No model or API calls."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "20261130_landing-page-preview"
url = (OUT / "20261130_fcv-landing-page-preview-v2.html").as_uri()
with sync_playwright() as p:
    print("Driver ready", flush=True)
    browser = p.chromium.launch(channel="msedge", headless=False, timeout=180000)
    page = browser.new_page(viewport={"width":1440,"height":1100})
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: requests.append(request.url))
    page.goto(url)
    print("Preview loaded", flush=True)
    assert page.locator("h1").count() == 1
    assert page.locator("#start-btn").is_disabled()
    assert page.locator(".zone-lbl").all_text_contents() == ["Primary project document", "Supporting project package", "Wider country and FCV context"]
    page.get_by_role("button", name="How this tool works").click()
    assert page.locator("#onboarding-modal").is_visible()
    page.locator("#onboarding-cta-btn").click()
    page.locator("#climate-lens").click()
    assert page.locator("#climate-lens").get_attribute("aria-pressed") == "true"
    page.locator("#climate-lens").click()
    page.locator("#mode-express").focus()
    page.keyboard.press("ArrowRight")
    assert page.locator("#mode-stepbystep").get_attribute("aria-checked") == "true"
    page.keyboard.press("ArrowLeft")
    page.locator("#optional-settings-toggle").click()
    assert page.locator("#optional-settings-body").is_visible()
    page.locator("#context-toggle").click()
    assert page.locator("#context-box-body").is_hidden()
    page.locator("#context-toggle").click()
    page.locator("#optional-settings-toggle").click()
    page.locator("#ip").set_input_files({"name":"preview-example.txt","mimeType":"text/plain","buffer":b"Local preview only"})
    assert page.locator(".preview-files").inner_text() == "preview-example.txt"
    page.locator("#ip").set_input_files([])
    page.locator(".preview-files").evaluate("el=>el.remove()")
    measurements = []
    for width in (1440, 768, 390, 320):
        page.set_viewport_size({"width":width,"height":1100})
        page.evaluate("window.scrollTo(0,0)")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), f"Overflow at {width}"
        measurements.append({"width":width,"scroll_width":page.evaluate("document.documentElement.scrollWidth")})
        page.screenshot(path=str(OUT / f"preview-{width}-v2.png"), full_page=True)
    assert not errors, errors
    assert not any(u.startswith(("https:","http:")) for u in requests), requests
    result = {"verdict":"PASS", "viewports":measurements, "javascript_errors":errors,"remote_requests":0,"checks":["single title","upload order","disabled assessment","guide dialog","lens toggle","keyboard workflow","optional settings","context disclosure","local file selection"]}
    (OUT / "browser-checks-v2.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result),flush=True)
    browser.close()
