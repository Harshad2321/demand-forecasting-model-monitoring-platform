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
        env={
            **os.environ,
            "TALLY_TRAIN_KEY": "",
            "TALLY_APPROVE_KEY": "",
            "TALLY_KEY": key,
            "LEDGER_HOME": tmp,
        },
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
                p.set_default_timeout(7500)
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
                p.locator(".watchlist button").first.click()
                p.locator("#quantity").fill("372")
                p.locator("#reason").select_option("Case pack rounding")
                p.screenshot(path=f"docs/review{'-mobile' if w < 500 else ''}.png")
                p.get_by_text("Save review", exact=True).click()
                p.get_by_text("Review replenishment", exact=True).click()
                p.get_by_text("Reviewed", exact=True).click()
                assert p.locator(".ledger tbody tr").count() == 1
                p.get_by_text("With draft", exact=True).click()
                p.locator("#draftImpact").wait_for()
                assert "USD vs proposal" in p.locator("#draftImpact").inner_text()
                with p.expect_download() as exported:
                    p.get_by_text("Export draft", exact=True).click()
                assert (
                    ",372,Reviewed,Case pack rounding"
                    in Path(exported.value.path()).read_text()
                )
                p.locator(".ledger .approved").click()
                p.get_by_text("Undo review", exact=True).click()
                p.get_by_text("No matching proposals", exact=False).wait_for()
                assert "0 USD vs proposal" in p.locator("#draftImpact").inner_text()
                p.get_by_text("At issue", exact=True).click()
                p.get_by_text("Cycle outcomes are hidden", exact=False).wait_for()
                p.locator("nav button").first.click()
                p.locator(".replay input").wait_for()
                p.get_by_text("Day 0 / 28", exact=False).wait_for()
                p.get_by_label("Play replay").click()
                p.get_by_text("Day 1 / 28", exact=False).wait_for()
                p.get_by_label("Pause replay").click()
                p.locator(".legend button").click()
                assert (
                    p.locator(".legend button").get_attribute("aria-pressed") == "false"
                )
                p.locator(".compact button").click()
                p.locator("#origin").select_option("1801")
                p.get_by_text("Day 28 / 28 · Jan 31", exact=True).wait_for()
                p.get_by_text("Bias", exact=True).first.click()
                p.locator(".cell").first.click()
                p.get_by_text("Backtest history", exact=True).wait_for()
                p.locator("nav button").nth(4).click()
                p.locator("#maturity").select_option("0")
                p.get_by_text("Waiting for actual sales.", exact=False).wait_for()
                p.locator("#release").select_option("demo-4")
                p.get_by_text("Ridge 10 · Issued", exact=False).wait_for()
                p.locator("#maturity").select_option("7")
                p.get_by_text("2,100 observations", exact=False).wait_for()
                p.locator("#group").select_option("CA")
                p.locator(".columns button").first.click()
                p.get_by_text("CA · 2015-08-16", exact=True).wait_for()
                p.locator("nav button").first.click()
                p.get_by_text("Reset", exact=True).click()
                p.get_by_text("300 store-product series", exact=True).wait_for()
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
                        p.get_by_label("Operator key").fill(key)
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
