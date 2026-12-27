"""Exercise the actual study desk, pen, page selection, printing and downloads."""

import os
import sys
from contextlib import contextmanager
from http.server import ThreadingHTTPServer
from io import BytesIO
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from pypdf import PdfReader


def open_controls(page):
    if not page.locator("#controls").is_visible():
        page.click("#toggle")
    expect(page.locator("#go")).to_be_enabled()


def upload(page, path):
    open_controls(page)
    page.set_input_files("#file", path)
    expect(page.locator("#heading")).to_have_text("학습 범위")
    open_controls(page)


def choose(page, mode):
    open_controls(page)
    page.click(f'[data-mode="{mode}"]')


def fits(page, width):
    assert page.evaluate("document.documentElement.scrollWidth") <= width


def practice(page, width):
    expect(page.locator("#answer")).to_be_visible()
    fits(page, width)
    if width in (375, 1280) and os.environ.get("CAPTURE_README") == "1":
        page.screenshot(
            path="docs/recall.png" if width == 1280 else "docs/mobile.png",
            full_page=True,
        )
    if width == 1280 and os.environ.get("CAPTURE_FEEDBACK") == "1":
        page.screenshot(path="docs/desk3.png", full_page=True)
    page.click("#zoom")
    expect(page.locator("aside")).to_be_hidden()
    page.keyboard.press("Escape")
    expect(page.locator("aside")).to_be_visible()
    page.fill("#memo", "풀이 기록")
    page.click("#draw")
    page.locator("#ink").scroll_into_view_if_needed()
    box = page.locator("#ink").bounding_box()
    page.mouse.move(box["x"] + 20, box["y"] + 65)
    page.mouse.down()
    page.mouse.move(box["x"] + 125, box["y"] + 74, steps=12)
    page.mouse.up()
    expect(page.locator("#undo")).to_be_enabled()
    with page.expect_download() as note:
        page.click("#save-note")
    assert note.value.path().read_bytes().startswith(b"\x89PNG")
    page.click("#undo")
    expect(page.locator("#undo")).to_be_disabled()
    page.click("#reference")
    expect(page.locator("#excerpt")).to_contain_text("가속도")
    page.fill("#expression", "x² − 9 = 0")
    page.fill("#attempt", "-3,3")
    page.click('#calculate button[value="no"]')
    expect(page.locator("#calculation")).to_contain_text("정답")
    page.fill("#steps", "x²=9\nx=3")
    page.click('#calculate button[value="no"]')
    expect(page.locator("#calculation")).to_contain_text("해 누락")
    page.fill("#expression", "2x² = 18")
    page.locator("#calculate summary").click()
    page.fill("#revision", "x²=9 | /2\nx=±3")
    page.click('#calculate button[value="no"]')
    expect(page.locator("#calculation")).to_contain_text("변화 +1")
    expect(page.locator("#calculation .stage img")).to_have_count(4)
    expect(page.locator("#calculation .error")).to_have_count(0)
    assert page.locator("#calculation img").evaluate_all(
        "items => items.every(img => img.complete && img.naturalWidth > 0)"
    )
    form = page.locator("#calculate").bounding_box()
    result = page.locator("#calculation").bounding_box()
    assert result["width"] > 240
    assert (
        result["y"] >= form["y"] + form["height"] - 1
        or result["x"] + result["width"] <= form["x"] + 1
    )
    if width == 1280 and os.environ.get("CAPTURE_FEEDBACK") == "1":
        page.locator("#reader").evaluate("(el) => el.scrollTop = 0")
        page.screenshot(path="docs/feedback.png")
    page.keyboard.press("Escape")
    page.fill("#answer", "가속도")
    page.click("#check")
    expect(page.locator("#feedback")).to_contain_text("일치")
    page.click("#check")
    expect(page.locator("#memo")).to_have_value("")
    fits(page, width)


def math_sheet(page, width):
    open_controls(page)
    page.click("#math-sample")
    expect(page.locator(".student .equation img")).to_have_count(8, timeout=18000)
    page.wait_for_function(
        "Array.from(document.querySelectorAll('.equation img')).every(el => el.complete && el.naturalWidth)"
    )
    fits(page, width)
    page.evaluate("window.scrollTo(0,0)")
    if os.environ.get("CAPTURE_FEEDBACK") == "1":
        page.screenshot(path=f"docs/math-{width}.png", full_page=True)
    teacher = page.locator(".teacher summary")
    teacher.click()
    expect(page.locator(".teacher .equation img")).to_have_count(6)
    assert page.locator(".teacher .equation").evaluate_all(
        "items => items.every(el => el.clientWidth>0 && el.scrollWidth<=el.clientWidth+1)"
    )
    first = page.locator(".teacher .equation img").first
    first.click()
    enlarged = page.locator(".formula-viewer img")
    expect(enlarged).to_be_visible()
    assert enlarged.bounding_box()["width"] > first.bounding_box()["width"]
    page.keyboard.press("Escape")
    expect(enlarged).to_have_count(0)
    teacher.click()
    page.locator(".turn-page button").last.click()
    expect(page.locator(".student .exercise:visible")).to_have_count(2)
    page.locator(".turn-page button").first.click()
    expect(page.locator(".student .exercise:visible")).to_have_count(3)
    buttons = page.locator(".write-here")
    buttons.first.click()
    page.click("#type")
    page.fill("#memo", "첫 문항 풀이")
    buttons.nth(1).click()
    expect(page.locator("#memo")).to_have_value("")
    buttons.first.click()
    expect(page.locator("#memo")).to_have_value("첫 문항 풀이")
    page.click("#draw")
    ink = page.locator("#ink")
    ink.scroll_into_view_if_needed()
    box = ink.bounding_box()
    page.mouse.click(box["x"] + 50, box["y"] + 40)
    page.click("#magnify")
    page.wait_for_function(
        "document.querySelector('#pad').classList.contains('enlarged')"
    )
    assert abs(ink.bounding_box()["width"] / box["width"] - 2) < 0.02
    assert ink.evaluate(
        """c=>{const s=c.width/c.clientWidth;return c.getContext('2d').getImageData(Math.round(100*s),Math.round(80*s),1,1).data[3]>0}"""
    )
    page.click("#magnify")
    page.click("#annotate")
    expect(page.locator("#written")).to_contain_text("첫 문항 풀이")
    expect(page.locator("#my-ink")).to_be_visible()
    page.keyboard.press("Escape")
    page.click("#type")
    fits(page, width)
    print(width, "MathJax, per-question notes and zoom OK", flush=True)


def papers(page, width):
    upload(page, "examples/mechanics.md")
    page.fill("#pages", "9")
    page.click("#go")
    expect(page.locator("#status")).to_contain_text("Check")
    page.fill("#pages", "2")
    choose(page, "exam")
    page.click("#go")
    expect(page.locator("a")).to_have_count(2, timeout=20000)
    assert "운동" in page.locator("#result").text_content()
    assert "가속도" not in page.locator("#result").text_content()
    fits(page, width)
    with page.expect_download() as d:
        page.locator("a").first.click()
    assert d.value.path().read_bytes().startswith(b"%PDF")
    page.locator(".teacher summary").click()
    printed = PdfReader(BytesIO(page.pdf(format="A4")))
    txt = "".join(p.extract_text() for p in printed.pages).replace(" ", "")
    assert "모의고사" in txt and "교사용" not in txt
    upload(page, "examples/lab.txt")
    choose(page, "worked")
    page.select_option("#format", "docx")
    page.fill("#pages", "2")
    page.click("#go")
    expect(page.locator("#result")).to_contain_text("-3/2", timeout=15000)
    assert not page.locator("details").last.evaluate("e=>e.open")
    page.click(".editor summary")
    page.locator(".editor textarea").first.fill("문제지\n1. [[x² + 1]]")
    page.locator(".editor textarea").last.fill("비공개 해설\n수정한 정답")
    page.click(".editor button")
    expect(page.locator("#status")).to_contain_text("강사 편집본")
    assert "수정한 정답" not in page.locator(".student").text_content()
    with page.expect_download() as edited:
        page.locator("a").first.click()
    from zipfile import ZipFile

    with ZipFile(edited.value.path()) as doc:
        xml = doc.read("word/document.xml").decode()
        assert "m:oMath" in xml and "수정한 정답" not in xml
    upload(page, "examples/force/teacher.pdf")
    page.click("#reference")
    expect(page.locator("#excerpt img")).to_be_visible(timeout=15000)
    assert page.locator("#excerpt img").evaluate("img=>img.naturalHeight") > 500
    page.click("#ref-text")
    expect(page.locator("#excerpt")).to_contain_text("force")
    page.keyboard.press("Escape")


def retry(page, width):
    open_controls(page)
    page.click("#sample")
    expect(page.locator("#filename")).to_contain_text("일반물리학")
    choose(page, "recall")
    page.fill("#count", "2")
    page.fill("#pages", "1-2")
    page.click("#go")
    page.fill("#answer", "속력")
    page.click("#check")
    expect(page.locator("#feedback")).to_contain_text("가속도")
    fits(page, width)
    page.click("#check")
    page.fill("#answer", "에너지")
    page.press("#answer", "Enter")
    expect(page.locator("#feedback")).to_contain_text("일치")
    page.click("#check")
    expect(page.locator("#status")).to_contain_text("1 / 2")
    page.get_by_text("오답만 다시 풀기").click()
    expect(page.locator("#number")).to_contain_text("01 / 01")
    page.fill("#answer", "가속도")
    page.click("#check")
    expect(page.locator("#feedback")).to_contain_text("일치")
    page.click("#check")
    expect(page.locator("#result")).to_contain_text("모두 맞혔습니다")
    choose(page, "deck")
    page.click("#go")
    with page.expect_download() as download:
        page.locator("a").click()
    assert "가속도" in download.value.path().read_text(encoding="utf-8")
    upload(page, "examples/paper.txt")
    choose(page, "paper")
    page.select_option("#format", "pdf")
    page.fill("#pages", "2")
    page.click("#go")
    expect(page.locator("#result")).to_contain_text("답 · 7", timeout=15000)
    assert "답 · 25" not in page.locator("#result").text_content()
    fits(page, width)


@contextmanager
def desk():
    if "--serve" not in sys.argv:
        yield "http://127.0.0.1:8765"
        return

    from ngt.web import Handler

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    with desk() as url, sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.environ.get("CHROMIUM", "/usr/bin/chromium")
        )
        for width in (375, 1280):
            errors = []
            page = browser.new_page(viewport={"width": width, "height": 900})
            page.set_default_timeout(7000)
            page.on("pageerror", lambda error, log=errors: log.append(error))
            page.goto(url)
            practice(page, width)
            print(width, "pen, focus, source and calculation OK", flush=True)
            math_sheet(page, width)
            papers(page, width)
            print(width, "print separation, downloads and PDF source OK", flush=True)
            retry(page, width)
            assert not errors, errors
            print(width, "retry, deck and exam OK", flush=True)
            page.close()
        if "--serve" in sys.argv:
            from checks.tablet import handwriting

            handwriting(browser, url)
        browser.close()
