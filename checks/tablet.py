"""Exercise browser pointer dispatch and measure the pixels on a tablet viewport."""

import os
from io import BytesIO

from PIL import Image
from playwright.sync_api import expect


def handwriting(browser, url):
    page = browser.new_page(
        viewport={"width": 1024, "height": 768},
        device_scale_factor=2,
        has_touch=True,
        is_mobile=True,
    )
    errors = []
    page.on("pageerror", lambda error: errors.append(error))
    page.goto(url)
    ink = page.locator("#ink")
    expect(page.locator("#penbar")).to_be_visible()
    ink.scroll_into_view_if_needed()
    session = page.context.new_cdp_session(page)

    def bounds():
        return ink.evaluate("""canvas => {
          const {width,height} = canvas;
          const pixels = canvas.getContext('2d').getImageData(0,0,width,height).data;
          let left=width, top=height, right=-1, bottom=-1, n=0;
          for(let y=0; y<height; y++) for(let x=0; x<width; x++) {
            if (pixels[(y*width+x)*4+3] < 80) continue;
            left=Math.min(left,x); right=Math.max(right,x);
            top=Math.min(top,y); bottom=Math.max(bottom,y); n++;
          }
          return [right-left+1,bottom-top+1,n];
        }""")

    def touch(points):
        box = ink.bounding_box()
        for i, (x, y) in enumerate(points):
            session.send(
                "Input.dispatchTouchEvent",
                {
                    "type": "touchMove" if i else "touchStart",
                    "touchPoints": [{"x": box["x"] + x, "y": box["y"] + y}],
                },
            )
        session.send(
            "Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}
        )

    def pen(y, pressure):
        box = ink.bounding_box()
        for i in range(13):
            session.send(
                "Input.dispatchMouseEvent",
                {
                    "type": "mousePressed"
                    if i == 0
                    else "mouseReleased"
                    if i == 12
                    else "mouseMoved",
                    "pointerType": "pen",
                    "button": "left",
                    "buttons": 0 if i == 12 else 1,
                    "x": box["x"] + 50 + i * 8,
                    "y": box["y"] + y,
                    "force": pressure if i < 12 else 0,
                },
            )

    assert bounds()[2] == 0
    scroll = page.evaluate("scrollY")
    touch([(40, 40), (60, 60), (80, 80), (100, 100), (120, 120)])
    diagonal = bounds()
    assert diagonal[2] > 100 and abs(diagonal[0] - diagonal[1]) <= 2, diagonal
    assert scroll == page.evaluate("scrollY")
    page.tap("#eraser")
    expect(page.locator("#eraser")).to_have_attribute("aria-pressed", "true")
    touch([(80, 80)])
    assert bounds()[2] == 0
    page.tap("#undo")
    assert bounds() == diagonal
    page.tap("#redo")
    assert bounds()[2] == 0
    page.tap('[data-size="4"]')
    page.tap('[data-color="#b04228"]')
    page.tap("#stylus")
    touch([(20, 20), (150, 50)])
    assert bounds()[2] == 0
    pen(72, 0.12)
    light = bounds()[2]
    page.tap("#undo")
    pen(72, 0.95)
    heavy = bounds()[2]
    assert heavy > light * 1.4 > 0, (light, heavy)
    with page.expect_download() as saved:
        page.tap("#save-note")
    image = Image.open(BytesIO(saved.value.path().read_bytes())).convert("RGB")
    r, g, b = image.getpixel(((24 + 90) * 2, (64 + 72) * 2))
    assert r > 2 * g and r > 2 * b, (r, g, b)
    page.tap("#undo")
    page.tap("#stylus")
    page.tap('[data-size="2.4"]')
    page.tap('[data-color="#224d81"]')
    touch([(50, 50), (70, 70), (90, 90), (110, 110), (130, 130)])
    page.set_viewport_size({"width": 820, "height": 1180})
    page.evaluate(
        "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))"
    )
    width, height, n = bounds()
    assert n > 0 and abs(width - height) <= 3, (width, height)
    assert page.evaluate("document.documentElement.scrollWidth") <= 820
    if os.environ.get("CAPTURE_README") == "1":
        page.tap("#undo")
        for path in [
            [(42, 52), (58, 68), (76, 88)],
            [(75, 50), (61, 69), (42, 89)],
            [(80, 42), (82, 37), (88, 35), (94, 39), (92, 44), (80, 55), (95, 55)],
            [(117, 70), (137, 70)],
            [
                (180, 64),
                (176, 69),
                (166, 70),
                (161, 64),
                (161, 55),
                (166, 50),
                (174, 50),
                (181, 55),
                (180, 70),
                (173, 86),
                (164, 91),
            ],
            [(205, 63), (230, 63)],
            [(205, 76), (230, 76)],
            [
                (268, 49),
                (260, 49),
                (254, 57),
                (251, 72),
                (253, 85),
                (260, 89),
                (269, 84),
                (274, 69),
                (274, 57),
                (268, 49),
            ],
        ]:
            touch(path)
        page.locator("#scratch").screenshot(path="docs/tablet.png")
    page.tap("#math-sample")
    expect(page.locator(".student .equation img")).to_have_count(8, timeout=20000)
    page.locator(".write-here").first.tap()
    ink.scroll_into_view_if_needed()
    for path in [
        [(48, 45), (67, 53), (47, 60), (67, 67), (61, 77), (45, 79)],
        [(35, 88), (80, 88)],
        [(45, 104), (56, 98), (66, 104), (58, 115), (44, 127), (69, 127)],
    ]:
        touch(path)
    assert bounds()[2] > 100
    page.locator(".turn-page button").last.tap()
    page.locator(".turn-page button").first.tap()
    page.locator(".write-here").first.tap()
    assert bounds()[2] > 100
    if os.environ.get("CAPTURE_FEEDBACK") == "1":
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path="docs/tablet3.png")
    assert not errors, errors
    page.close()
    print(
        "Tablet touch, pen pressure, undo/redo, rotation and saved ink OK", flush=True
    )
