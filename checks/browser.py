from playwright.sync_api import expect, sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/chromium")
    for width in (375, 1280):
        page = browser.new_page(viewport={"width": width, "height": 900})
        page.goto("http://127.0.0.1:8765")
        page.set_input_files("#file", "examples/mechanics.md")
        expect(page.locator("#go")).to_be_enabled()
        page.fill("#pages", "9")
        page.click("#go")
        expect(page.locator("#status")).to_contain_text("Check")
        page.fill("#pages", "2")
        page.select_option("#mode", "exam")
        page.click("#go")
        expect(page.locator("a")).to_have_count(2, timeout=20000)
        assert "운동" in page.locator("#result").text_content()
        assert "가속도" not in page.locator("#result").text_content()
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        with page.expect_download() as d:
            page.locator("a").first.click()
        assert d.value.path().read_bytes().startswith(b"%PDF")
        print(width, d.value.suggested_filename)
        page.set_input_files("#file", "examples/lab.txt")
        expect(page.locator("#go")).to_be_enabled()
        page.select_option("#mode", "worked")
        page.select_option("#format", "docx")
        page.fill("#pages", "2")
        page.click("#go")
        expect(page.locator("#result")).to_contain_text("-3/2", timeout=15000)
        assert not page.locator("details").last.evaluate("e=>e.open")
    browser.close()
