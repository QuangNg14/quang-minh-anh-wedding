"""Playwright guest-flow regressions. Run from the repository root; see README."""
import os
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


class GuestMotion(unittest.TestCase):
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
        engine = os.environ.get("PW_BROWSER", "chromium")
        channel = os.environ.get("PW_CHANNEL")
        cls.browser = getattr(driver, engine).launch(**({"channel": channel} if channel else {}))
        cls.addClassCleanup(cls.browser.close)

    def page(self, width=390, height=844, query="", motion="no-preference"):
        page = self.browser.new_page(viewport={"width": width, "height": height}, reduced_motion=motion, has_touch=width < 800)
        self.addCleanup(page.close)
        page.route("https://open.spotify.com/**", lambda route: route.abort())
        page.goto(self.url + query)
        page.wait_for_function("window.__siteReady === true")
        page.evaluate("document.fonts.ready")
        return page

    def test_interrupted_door_reveal_and_replay(self):
        page = self.page()
        for _ in range(2):
            page.locator(".intro__enter").press("Enter")
            page.wait_for_selector(".intro.is-opening")
            page.keyboard.press("Escape")
            expect(page.locator("#main")).to_be_focused()
            self.assertEqual(page.locator(".hero__names").evaluate("e => getComputedStyle(e).opacity"), "1")
            self.assertEqual(page.locator(".entrance__response").evaluate("e => getComputedStyle(e).opacity"), "1")
            expect(page.locator("#address-dialog")).not_to_be_visible()
            page.locator(".doors-btn").click()
            expect(page.locator(".intro__door")).to_be_focused()

    def test_mobile_navigation_and_open_envelope_fit(self):
        page = self.page(query="?intro=0")
        right_gap = page.evaluate("""() => document.querySelector('.topbar').getBoundingClientRect().right -
            document.querySelector('.menu-btn').getBoundingClientRect().right""")
        self.assertAlmostEqual(right_gap, 0, delta=2)
        page.locator(".address-link").tap()
        envelope = page.locator(".envelope")
        expect(envelope).to_have_attribute("data-open", "true")
        envelope.evaluate("""async e => { await new Promise(requestAnimationFrame);
            await Promise.all(e.getAnimations({subtree:true}).map(a => a.finished)); }""")
        dialog = page.locator("#address-dialog")
        self.assertEqual(dialog.evaluate("e => e.scrollWidth - e.clientWidth"), 0)
        pocket = page.locator(".envelope__pocket").bounding_box()
        self.assertLessEqual(pocket["y"] + pocket["height"], 844)
        for control in ["#rsvp-name", "#rsvp-address", "#rsvp-contact", ".rsvp-submit"]:
            page.locator(control).scroll_into_view_if_needed()
            self.assertTrue(page.locator(control).evaluate("""e => {
                const r=e.getBoundingClientRect();
                return [r.left+8,r.right-8].every(x => e.contains(document.elementFromPoint(x,r.y+r.height/2)));
            }"""), control)
        page.locator(".letter__dismiss").tap()
        expect(page.locator(".address-link")).to_be_focused()

    def test_details_form_opens_navigation_only_after_storage_acknowledges(self):
        page = self.page(query="?intro=0", motion="reduce")
        endpoint = self.url + "fixture-invitations"
        def config(route):
            source = (Path(__file__).resolve().parents[1] / "js" / "config.js").read_text(encoding="utf-8")
            route.fulfill(content_type="text/javascript", body=source.replace("RSVP_ENDPOINT = ''", f"RSVP_ENDPOINT = '{endpoint}'"))
        page.route("**/js/config.js", config)
        captured = []
        def save(route):
            captured.append(route.request.post_data)
            route.fulfill(json={"ok": len(captured) == 2})
        page.route(endpoint, save)
        page.reload()
        page.locator(".address-link").tap()
        page.get_by_placeholder("Your name(s)", exact=True).fill("Example household")
        page.get_by_placeholder("Street address, apartment/unit, city, state/province, postal code, country").fill("12 Example St, Sample City")
        page.get_by_placeholder("Email, WhatsApp, phone, Facebook Messenger, or another preferred contact method (optional)").fill("name@example.org")
        page.get_by_role("button", name="SHARE MY DETAILS", exact=True).click()
        expect(page.locator(".rsvp-error")).to_be_visible()
        expect(page.locator("#menu")).to_be_hidden()
        page.get_by_role("button", name="SHARE MY DETAILS", exact=True).click()
        expect(page.locator(".menu__receipt")).to_be_focused()
        destination = page.locator('#menu a[href="#schedule"]')
        expect(destination).to_be_visible()
        self.assertGreaterEqual(destination.bounding_box()["height"], 44)
        self.assertIn("name@example.org", captured[-1])
        destination.click()
        expect(page.locator("#menu")).to_be_hidden()
        self.assertTrue(page.url.endswith("#schedule"))

    def test_desktop_keyboard_navigation_and_music(self):
        page = self.page(1440, 900, "?intro=0")
        page.route("https://open.spotify.com/**", lambda route: route.fulfill(content_type="text/html", body=""))
        page.locator(".doors-btn").focus()
        page.keyboard.press("Tab")
        expect(page.locator(".music-btn")).to_be_focused(timeout=500)
        page.keyboard.press("Enter")
        expect(page.locator(".music-drawer__close")).to_be_focused(timeout=500)
        page.keyboard.press("Escape")
        expect(page.locator(".music-btn")).to_be_focused(timeout=500)

    def test_reduced_motion_opens_without_a_spatial_transition(self):
        page = self.page(motion="reduce")
        page.locator(".intro__door").press("Space")
        self.assertEqual(page.locator(".intro__stage").evaluate("e=>getComputedStyle(e).transform"), "none")
        expect(page.locator("#intro")).to_be_hidden()
        page.locator(".address-link").click()
        expect(page.locator(".envelope")).to_have_attribute("data-open", "true")
        self.assertEqual(page.locator(".envelope-stage").evaluate("e=>getComputedStyle(e).transform"), "none")
        moving = page.locator(".envelope").evaluate("""e => e.getAnimations({subtree:true})
            .map(a=>a.transitionProperty).filter(p=>['transform','grid-template-rows'].includes(p))""")
        self.assertEqual(moving, [])
        page.keyboard.press("Escape")
        expect(page.locator(".address-link")).to_be_focused()

    def test_returning_from_a_photo_to_the_faq(self):
        page = self.page(1440, 900, "?intro=0")
        page.locator(".menu-btn").click()
        page.locator('#menu [href="#story"]').click()
        page.locator(".polaroid").first.click()
        page.keyboard.press("Escape")
        page.locator(".menu-btn").click()
        page.locator('#menu [href="#faq"]').click()
        faq = page.locator(".faq details").last
        faq.locator("summary").click(timeout=5000)
        faq.locator(".js-open-letter-link").click()
        expect(page.locator("#address-dialog")).to_be_visible()


if __name__ == "__main__":
    unittest.main()
