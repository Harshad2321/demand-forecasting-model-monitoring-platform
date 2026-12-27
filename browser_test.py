"""Reproducible browser checks with an isolated registry."""

import os
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

with tempfile.TemporaryDirectory() as tmp:
    key = secrets.token_hex(20)
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app:app",
            "--port",
            "8796",
            "--log-level",
            "warning",
        ],
        env={**os.environ, "TALLY_KEY": key, "LEDGER_HOME": tmp},
    )
    try:
        for _ in range(80):
            try:
                urllib.request.urlopen("http://127.0.0.1:8796/ready").close()
                break
            except OSError:
                time.sleep(0.15)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="msedge" if os.name == "nt" else None)
            errors = []
            for w, h in [(1440, 1000), (390, 844)]:
                p = browser.new_page(viewport={"width": w, "height": h})
                p.on("pageerror", lambda error: errors.append(str(error)))
                p.goto("http://127.0.0.1:8796")
                p.wait_for_selector(".plot svg", timeout=6000)
                for i, slug in enumerate(
                    [
                        "overview",
                        "explorer",
                        "inventory",
                        "registry",
                        "monitoring",
                        "system",
                    ]
                ):
                    p.locator("nav button").nth(i).click()
                    p.wait_for_selector("nav button.on:nth-of-type(" + str(i + 1) + ")")
                    p.mouse.move(1, 1)
                    assert p.evaluate(
                        "document.documentElement.scrollWidth <= innerWidth"
                    ), slug
                    path = Path("docs") / (
                        slug + ("-mobile" if w < 500 else "") + ".png"
                    )
                    p.screenshot(path=path, full_page=w < 500 or i != 0)
                    print(w, slug)
                p.locator("nav button").first.click()
                p.locator(".plot svg").hover()
                p.locator(".tip").wait_for()
                p.get_by_text("Next", exact=True).click()
                p.get_by_text("9–16 of 300 series", exact=True).wait_for()
                p.locator("#search").fill("no-match")
                p.get_by_text("0–0 of 0 series", exact=True).wait_for()
                p.locator("#search").fill("")
                p.locator("th button").first.click()
                assert "↑" in p.locator("th button").first.inner_text()
                p.locator("#state").select_option("TX")
                p.wait_for_selector("#store option[value=TX_1]", state="attached")
                p.wait_for_function(
                    "document.querySelector('#store').options.length===4"
                )
                p.locator("#store").select_option("TX_1")
                p.get_by_text("30 store-product series", exact=True).wait_for()
                p.locator("tbody .link").first.click()
                p.get_by_text("1 store-product series", exact=True).wait_for()
                p.locator("#horizon").select_option("7")
                p.wait_for_function(
                    "document.querySelector('article p').textContent.includes('May 1')"
                )
                with p.expect_download() as dl:
                    p.get_by_text("Export CSV").click()
                assert len(Path(dl.value.path()).read_text().splitlines()) == 8
                p.locator("nav button").nth(2).click()
                p.locator("#lead").select_option("3")
                p.get_by_text("Effective cycle is 3", exact=False).wait_for()
                if w > 500:
                    p.locator("nav button").nth(3).click()

                    def confirm(btn):
                        btn.click()
                        p.locator("dialog input").fill(key)
                        p.get_by_text("Confirm", exact=True).click()

                    confirm(p.get_by_text("Roll back", exact=True))
                    p.get_by_text("Weekly naive · demo-1", exact=True).wait_for()
                    confirm(
                        p.locator("tr")
                        .filter(has_text="Weekday 56")
                        .get_by_text("Promote", exact=True)
                    )
                    p.get_by_text("Weekday 56 · demo-3", exact=True).wait_for()
                p.close()
            browser.close()
            assert not errors, errors
    finally:
        server.terminate()
        server.wait()
canvas = Image.new("RGB", (1080, 6 * 340), "white")
for j, path in enumerate(
    ["overview", "explorer", "inventory", "registry", "monitoring", "system"]
):
    for i, s in enumerate(["", "-mobile"]):
        img = Image.open(f"docs/{path}{s}.png")
        img.thumbnail((790 if not i else 275, 338))
        canvas.paste(img, (i * 790, j * 340))
canvas.save("review.tmp", format="PNG")
