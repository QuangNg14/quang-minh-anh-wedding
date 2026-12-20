"""Exercise the guest recording and local source override without external services."""
import base64
import re
import sys
import unittest

from playwright.sync_api import expect
from guest_motion import BrowserCase, QuietHandler


class AudioFixtureHandler(QuietHandler):
    def do_GET(self):
        if self.path != "/test-audio.mp3":
            return super().do_GET()
        data = self.server.recording
        self.send_response(200)
        self.send_header("Content-Type", "audio/mpeg")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class GuestAudio(BrowserCase):
    handler = AudioFixtureHandler

    def test_first_entry_requests_playback_and_updates_header_toggle(self):
        page = self.page(motion="reduce")
        audio = page.locator("#background-audio")
        self.assertTrue(audio.evaluate("e => e.paused && e.loop && e.src.startsWith('data:audio/mpeg;base64,')"))
        audio.evaluate("e => e.addEventListener('play', () => window.playRequested = true, {once: true})")
        page.locator(".intro__enter").tap()
        expect(page.locator("#intro")).to_be_hidden()
        page.wait_for_function("window.playRequested === true")
        toggle = page.get_by_role("button", name="Background music")
        expect(toggle).to_have_attribute("aria-pressed", "true")
        expect(page.locator("iframe")).to_have_count(0)
        expect(audio).to_be_hidden()
        # The menu shows no player; music keeps going while it is open and the header toggle pauses it.
        page.locator(".menu-btn").tap()
        expect(page.locator("#menu")).to_be_visible()
        expect(audio).to_be_hidden()
        self.assertFalse(audio.evaluate("e => e.paused"))
        page.keyboard.press("Escape")
        toggle.tap()
        expect(toggle).to_have_attribute("aria-pressed", "false")
        self.assertTrue(audio.evaluate("e => e.paused"))

    def test_embedded_mp3_decodes_and_advances(self):
        if sys.platform == "win32" and self.browser.browser_type.name == "webkit":
            self.skipTest("Windows WebKit cannot decode data: audio; the same MP3 is exercised over loopback")
        page = self.page(motion="reduce")
        page.locator(".intro__enter").tap()
        page.wait_for_function("document.querySelector('audio').currentTime > 0", timeout=15000)
        audio = page.locator("audio")
        self.assertGreater(audio.evaluate("e => e.duration"), 0)
        page.locator(".menu-btn").tap()
        audio.evaluate("e => e.pause()")
        page.keyboard.press("Escape")
        page.locator(".doors-btn").tap()
        page.locator(".intro__enter").tap()
        expect(page.locator("#intro")).to_be_hidden()
        self.assertTrue(audio.evaluate("e => e.paused"))

    def page_with_local_recording(self):
        page = self.page(motion="reduce")
        encoded = page.locator("audio").evaluate("e => e.src.split(',')[1]")
        self.server.recording = base64.b64decode(encoded, validate=True)

        def config(route):
            response = route.fetch()
            body = re.sub(r"MUSIC_SRC = '[^']*'", "MUSIC_SRC = 'test-audio.mp3'", response.text())
            route.fulfill(response=response, body=body)
        page.route("**/js/config.js", config)
        page.reload()
        self.unlock(page)
        page.wait_for_function("window.__siteReady === true")
        audio = page.locator("audio")
        self.assertTrue(audio.evaluate("e=>e.paused"))
        self.assertEqual(audio.evaluate("e=>e.src"), self.url + "test-audio.mp3")
        return page

    def test_local_recording_starts_on_entry(self):
        page = self.page_with_local_recording()
        page.locator(".intro__enter").tap()
        page.wait_for_function("document.querySelector('audio').currentTime > 0")

    def test_header_toggle_plays_and_pauses_after_skipped_entry(self):
        page = self.page_with_local_recording()
        page.keyboard.press("Escape")
        toggle = page.get_by_role("button", name="Background music")
        expect(toggle).to_have_attribute("aria-pressed", "false")
        toggle.tap()
        page.wait_for_function("document.querySelector('audio').currentTime > 0")
        expect(toggle).to_have_attribute("aria-pressed", "true")
        toggle.press("Space")
        expect(toggle).to_have_attribute("aria-pressed", "false")
        self.assertTrue(page.locator("audio").evaluate("e => e.paused"))
        page.locator(".doors-btn").tap()
        page.locator(".intro__enter").tap()
        expect(toggle).to_have_attribute("aria-pressed", "false")
        self.assertTrue(page.locator("audio").evaluate("e => e.paused"))

    def test_pause_after_skipping_entry_survives_first_gate_tap(self):
        page = self.page_with_local_recording()
        audio = page.locator("audio")
        page.keyboard.press("Escape")
        toggle = page.get_by_role("button", name="Background music")
        toggle.click()
        page.wait_for_function("document.querySelector('audio').currentTime > 0")
        toggle.click()
        expect(toggle).to_have_attribute("aria-pressed", "false")
        page.locator(".doors-btn").click()
        page.locator(".intro__enter").tap()
        expect(page.locator("#intro")).to_be_hidden()
        self.assertTrue(audio.evaluate("e=>e.paused"))


if __name__ == "__main__":
    unittest.main()
