"""Use a silent, locally served WAV fixture, never a guest's music service."""
import io
import re
import unittest
import wave

from playwright.sync_api import expect
from guest_motion import BrowserCase, QuietHandler


class AudioFixtureHandler(QuietHandler):
    def do_GET(self):
        if self.path != "/test-audio.wav":
            return super().do_GET()
        recording = io.BytesIO()
        with wave.open(recording, "wb") as track:
            track.setparams((1, 2, 44100, 0, "NONE", "not compressed"))
            track.writeframes(bytes(88200))
        data = recording.getvalue()
        self.send_response(200)
        self.send_header("Content-Type", "audio/wav")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class GuestAudio(BrowserCase):
    handler = AudioFixtureHandler

    def test_unconfigured_site_has_no_music_button_or_player(self):
        page = self.page(motion="reduce")
        page.locator(".intro__enter").tap()
        expect(page.locator("#intro")).to_be_hidden()
        expect(page.locator(".topbar button")).to_have_count(2)
        expect(page.locator("iframe")).to_have_count(0)
        page.locator(".menu-btn").tap()
        expect(page.locator("audio")).to_be_hidden()
        self.assertFalse(page.locator("audio").get_attribute("src"))

    def test_embedded_local_recording_starts_on_entry_and_respects_pause_on_replay(self):
        page = self.page(motion="reduce")
        def config(route):
            response = route.fetch()
            body = re.sub(r"MUSIC_SRC = '[^']*'", "MUSIC_SRC = 'test-audio.wav'", response.text())
            route.fulfill(response=response, body=body)
        page.route("**/js/config.js", config)
        page.route("blob:" + self.url + "**", lambda route: route.continue_())
        page.reload()
        self.unlock(page)
        page.wait_for_function("window.__siteReady === true")
        audio = page.locator("audio")
        self.assertTrue(audio.evaluate("e=>e.paused"))
        page.locator(".intro__enter").tap()
        page.wait_for_function("!document.querySelector('audio').paused && document.querySelector('audio').currentTime > 0")
        page.locator(".menu-btn").click()
        expect(audio).to_be_visible()
        audio.evaluate("e=>e.pause()")
        page.keyboard.press("Escape")
        page.locator(".doors-btn").click()
        page.locator(".intro__enter").tap()
        expect(page.locator("#intro")).to_be_hidden()
        self.assertTrue(audio.evaluate("e=>e.paused"))


if __name__ == "__main__":
    unittest.main()
