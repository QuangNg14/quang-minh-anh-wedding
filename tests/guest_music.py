"""Offline music regressions. Run with the same Playwright environment as guest_motion.py."""
import os
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


PLAYER = "https://open.spotify.com/embed/track/44AyOl4qVkzS48vBsbNXaC"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


class GuestMusic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=root))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/"
        driver = sync_playwright().start()
        cls.addClassCleanup(driver.stop)
        channel = os.environ.get("PW_CHANNEL")
        cls.browser = getattr(driver, os.environ.get("PW_BROWSER", "chromium")).launch(
            **({"channel": channel} if channel else {}))
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.page = self.browser.new_page(reduced_motion="reduce")
        self.addCleanup(self.page.close)
        self.remote = []

        def offline(route):
            if route.request.url.startswith(self.url):
                route.continue_()
            else:
                self.remote.append(route.request.url)
                route.abort()

        self.page.route("**/*", offline)
        self.sound = self.page.locator(".sound-btn")
        self.music = self.page.locator(".music-btn")
        self.door = self.page.locator(".intro__door")

    def enter(self):
        self.page.goto(self.url)
        self.page.wait_for_function("window.__siteReady === true")
        self.assertEqual(self.remote, [])
        self.door.press("Enter")
        expect(self.page.locator("#main")).to_be_focused()

    def test_spotify_isolated_opt_in_stops_on_invitation_and_replay(self):
        requests = []

        def player(route):
            requests.append(route.request)
            route.fulfill(content_type="text/html", body="<button>Play</button>")

        self.page.route(PLAYER + "*", player)
        self.enter()
        expect(self.sound).to_have_accessible_name("Listen on Spotify")
        self.assertEqual(requests, [])
        self.sound.click()
        frame = self.page.frame_locator("[data-spotify-slot] iframe")
        frame.get_by_role("button", name="Play").click()
        self.assertEqual(len(requests), 1)
        self.assertEqual(requests[0].resource_type, "document")
        self.assertNotIn("referer", requests[0].headers)
        self.assertTrue(frame.locator("body").evaluate("""() => {
            try { void parent.document; return false; } catch (e) { return e.name === 'SecurityError'; }
        }"""))
        expect(self.page.get_by_text("Opening the menu or invitation", exact=False)).to_be_visible()
        self.page.locator(".address-link").click()
        expect(self.page.locator("[data-spotify-slot] iframe")).to_have_count(0)
        self.page.locator(".letter__dismiss").click()
        expect(self.sound).to_have_accessible_name("Listen on Spotify")
        self.page.locator(".doors-btn").click()
        self.door.press("Enter")
        self.assertEqual(len(requests), 1)
        self.assertEqual(self.remote, [])

    def test_blocked_spotify_does_not_claim_playing_or_block_fallback(self):
        self.enter()
        self.assertEqual(self.remote, [])
        self.music.press("Enter")
        expect(self.page.get_by_role("link", name="Open in Spotify")).to_be_visible()
        self.assertTrue(self.remote[0].startswith(PLAYER))
        expect(self.page.locator(".music-btn.is-playing")).to_have_count(0)
        self.sound.click()
        expect(self.page.locator("[data-spotify-slot] iframe")).to_have_count(0)
        self.sound.press("Enter")
        self.page.keyboard.press("Escape")
        expect(self.sound).to_be_focused()

    def test_licensed_audio_rejection_retry_pause_and_replay(self):
        def local_audio(route):
            response = route.fetch()
            body = response.text().replace("export const MUSIC_SRC = ''", "export const MUSIC_SRC = 'licensed.mp3'")
            route.fulfill(response=response, body=body)

        self.page.route("**/js/config.js", local_audio)
        self.page.add_init_script("""
        window.Audio = class extends EventTarget {
          constructor() { super(); window.song = this; this.plays = 0; this.paused = true; }
          play() {
            if (++this.plays === 1) return Promise.reject(new Error('Autoplay blocked'));
            this.paused = false; this.dispatchEvent(new Event('playing')); return Promise.resolve();
          }
          pause() { this.paused = true; this.dispatchEvent(new Event('pause')); }
        };
        """)
        self.enter()
        expect(self.sound).to_have_accessible_name("Play music")
        self.music.press("Enter")
        self.page.locator(".music-drawer__toggle").click()
        expect(self.page.locator(".music-btn.is-playing")).to_be_visible()
        self.page.keyboard.press("Escape")
        self.page.locator(".address-link").click()
        self.page.locator(".letter__dismiss").click()
        self.assertFalse(self.page.evaluate("song.paused"))
        self.sound.click()
        self.page.locator(".doors-btn").click()
        self.door.press("Enter")
        expect(self.sound).to_have_accessible_name("Play music")
        self.assertEqual(self.page.evaluate("[song.plays, song.paused]"), [2, True])
        self.assertEqual(self.remote, [])


if __name__ == "__main__":
    unittest.main()
