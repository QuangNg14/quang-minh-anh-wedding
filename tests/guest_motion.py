"""Playwright guest-flow regressions. Run from the repository root; see README."""
import os
import io
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from PIL import Image


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


class BrowserCase(unittest.TestCase):
    handler = QuietHandler

    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), partial(cls.handler, directory=root))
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
        # A failed fixture must never fall through to the real guest-address receiver.
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(self.url) else route.abort())
        page.goto(self.url + query)
        page.wait_for_function("window.__siteReady === true")
        page.evaluate("document.fonts.ready")
        return page


class GuestMotion(BrowserCase):
    def test_responsive_three_doors_on_desktop_and_main_door_only_on_phone(self):
        # Desktop: full-bleed 3-door villa facade spans edge-to-edge (zero left/right margins), with all 3 doors visible.
        desktop = self.page(1440, 900)
        d_box = desktop.locator(".intro__door").bounding_box()
        self.assertLessEqual(d_box["x"], 0)
        self.assertGreaterEqual(d_box["x"] + d_box["width"], 1440)
        # Left side door (24.2%..32.0%) and right side door (67.6%..75.7%) sit cleanly inside 0..1440.
        self.assertGreater(d_box["x"] + d_box["width"] * 0.242, 0)
        self.assertLess(d_box["x"] + d_box["width"] * 0.757, 1440)
        self.assertEqual(desktop.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)

        # Phone: main center arched door only; both flanking side doors sit off-screen.
        phone = self.page(390, 844)
        p_box = phone.locator(".intro__door").bounding_box()
        left_leaf = phone.locator(".intro__leaf--left").bounding_box()
        right_leaf = phone.locator(".intro__leaf--right").bounding_box()
        self.assertLess(p_box["x"] + p_box["width"] * 0.320, 0)
        self.assertGreater(p_box["x"] + p_box["width"] * 0.676, 390)
        self.assertGreater(left_leaf["x"], 20)
        self.assertLess(right_leaf["x"] + right_leaf["width"], 370)
        self.assertEqual(phone.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)

        # Short phone viewport (e.g. Safari/in-app browser toolbars): side doors stay masked and CTA stays visible.
        short_phone = self.page(375, 553)
        frame_mask = short_phone.locator(".intro__frame").evaluate(
            "e => getComputedStyle(e).maskImage || getComputedStyle(e).webkitMaskImage"
        )
        self.assertIn("linear-gradient", frame_mask)
        surround_clip = short_phone.locator(".intro__surround").evaluate("e => getComputedStyle(e).clipPath")
        self.assertIn("evenodd", surround_clip)
        enter_box = short_phone.locator(".intro__enter").bounding_box()
        self.assertLessEqual(enter_box["y"] + enter_box["height"], 553)
        self.assertEqual(short_phone.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)

    def test_door_stays_put_while_image_and_content_zoom_out_together(self):
        for width, height in [(390, 844), (1440, 900)]:
            with self.subTest(width=width):
                page = self.page(width, height)
                page.evaluate("""() => {
                    const el = s => document.querySelector(s);
                    const scale = s => el(s).getBoundingClientRect().width / el(s).offsetWidth;
                    const sample = () => ({
                        art: scale('.entrance__art'), text: scale('.entrance__header'),
                        frame: el('.intro__frame').getBoundingClientRect().width,
                        fixedStage: getComputedStyle(el('.intro__stage')).transform === 'none',
                        deadLink: el('#main').inert && getComputedStyle(el('.address-link')).visibility === 'visible',
                        left: new DOMMatrixReadOnly(getComputedStyle(el('.intro__leaf--left')).transform).m13,
                        right: new DOMMatrixReadOnly(getComputedStyle(el('.intro__leaf--right')).transform).m13,
                        facade: +getComputedStyle(el('#intro')).opacity
                    });
                    window.samples = [sample()];
                    function record() {
                        samples.push(sample());
                        if (!el('#intro').matches('.intro-done #intro')) requestAnimationFrame(record);
                    }
                    el('#intro').addEventListener('click', () => requestAnimationFrame(record), {once:true});
                }""")
                if width < 800:
                    page.locator(".intro__door").tap()
                else:
                    page.locator(".intro__enter").press("Enter")
                expect(page.locator("#intro")).to_be_hidden()
                samples = page.evaluate("samples")
                initial = samples[0]
                self.assertGreater(initial["art"], 1.1)
                self.assertGreater(initial["text"], 1.1)
                self.assertLess(abs(samples[-1]["art"] - 1), 0.01)
                self.assertTrue(all(b["art"] <= a["art"] + .002 for a, b in zip(samples, samples[1:])))
                self.assertTrue(all(abs(s["text"] - s["art"]) < .01 for s in samples))
                opening = [s for s in samples if s["frame"] and s["left"] * s["right"] < -.1]
                self.assertTrue(any(.1 < s["facade"] < .9 and 1.001 < s["art"] < initial["art"] for s in opening))
                self.assertTrue(all(abs(s["frame"] - initial["frame"]) < 1 for s in opening))
                self.assertTrue(all(s["fixedStage"] and not s["deadLink"] for s in opening))
                expect(page.locator("#main")).to_be_focused()
                page.locator(".address-link").click()
                expect(page.locator("#address-dialog")).to_be_visible()
                page.close()

    def test_portrait_framing_keeps_the_invitation_above_the_fountain(self):
        page = self.page(1440, 900, "?intro=0")
        covered = page.evaluate("""() => {
            const e = document.querySelector('.entrance').getBoundingClientRect();
            const a = document.querySelector('.entrance__art').getBoundingClientRect();
            return a.left <= e.left + 1 && a.top <= e.top + 1 && a.right >= e.right - 1 && a.bottom >= e.bottom - 1;
        }""")
        self.assertTrue(covered)
        for vw, vh, motion in [
            (360, 780, "no-preference"),
            (360, 780, "reduce"),
            (375, 812, "no-preference"),
            (390, 844, "no-preference"),
            (1280, 720, "no-preference"),
            (1440, 900, "no-preference"),
        ]:
            hp = self.page(vw, vh, "?intro=0", motion=motion)
            geom = hp.evaluate("""() => {
                const art = document.querySelector('.entrance__art');
                const a = art.getBoundingClientRect();
                const cs = getComputedStyle(art);
                const bgPosY = parseFloat((cs.backgroundPositionY || '50%').replace('%', '')) / 100;
                const imgAspect = 1086 / 1448;
                const scaledH = Math.max(a.height, a.width / imgAspect);
                const imgTop = a.top + (a.height - scaledH) * bgPosY;
                const finialTop = imgTop + scaledH * 0.329;
                const noteBottom = document.querySelector('.hero__note').getBoundingClientRect().bottom;
                const range = document.createRange();
                range.selectNodeContents(document.querySelector('.hero__title'));
                const titleLines = range.getClientRects().length;
                return { finialTop, noteBottom, titleLines };
            }""")
            self.assertEqual(geom["titleLines"], 1, f"Save The Date wrapped at {vw}x{vh}")
            self.assertLessEqual(
                geom["noteBottom"],
                geom["finialTop"] - 6,
                f"Header overlaps fountain finial at {vw}x{vh} ({motion}): note={geom['noteBottom']:.1f} finial={geom['finialTop']:.1f}",
            )

    def test_interrupted_door_reveal_and_replay(self):
        page = self.page()
        for _ in range(2):
            page.locator(".intro__enter").press("Enter")
            page.wait_for_selector(".intro.is-opening")
            page.keyboard.press("Escape")
            expect(page.locator("#main")).to_be_focused()
            self.assertEqual(page.locator(".hero__names").evaluate("e => getComputedStyle(e).opacity"), "1")
            expect(page.locator(".address-link")).to_be_visible()
            expect(page.locator("#address-dialog")).not_to_be_visible()
            page.locator(".doors-btn").click()
            expect(page.locator(".intro__door")).to_be_focused()

    def test_first_tap_while_scripts_are_loading(self):
        page = self.browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True)
        self.addCleanup(page.close)
        held = []
        page.route("**/js/main.js", lambda route: held.append(route))
        page.goto(self.url, wait_until="commit")
        page.locator(".intro__enter").tap()
        expect(page.locator("#intro.is-opening")).to_be_visible(timeout=800)
        held.pop().continue_()
        expect(page.locator("#intro")).to_be_hidden()
        expect(page.locator("#main")).to_be_focused()
        page.locator(".address-link").tap()
        expect(page.locator("#address-dialog")).to_be_visible()

    def test_late_module_does_not_close_the_gate_after_static_fallback(self):
        page = self.browser.new_page()
        self.addCleanup(page.close)
        held = []
        page.route("**/js/main.js", lambda route: held.append(route))
        page.goto(self.url, wait_until="commit")
        page.wait_for_timeout(2850)
        expect(page.locator("#intro")).to_be_visible()
        page.locator(".intro__enter").press("Enter")
        expect(page.locator("#intro")).to_be_hidden()
        expect(page.locator(".address-offline")).to_be_visible()
        held.pop().continue_()
        page.wait_for_function("window.__siteReady === true")
        expect(page.locator("#intro")).to_be_hidden(timeout=500)
        page.locator(".address-link").click()
        expect(page.locator("#address-dialog")).to_be_visible()

    def test_mobile_navigation_and_open_envelope_fit(self):
        page = self.page(query="?intro=0")
        right_gap = page.evaluate("""() => document.querySelector('.topbar').getBoundingClientRect().right -
            document.querySelector('.menu-btn').getBoundingClientRect().right""")
        self.assertAlmostEqual(right_gap, 0, delta=2)
        page.locator(".address-link").tap()
        envelope = page.locator(".envelope")
        page.wait_for_timeout(1600)
        expect(envelope).to_have_attribute("data-open", "false")
        self.assertTrue(page.locator("#invite-card").evaluate("e => e.inert"))
        with Image.open(io.BytesIO(envelope.screenshot())) as closed:
            red, green, _ = closed.convert("RGB").getpixel((closed.width // 2, closed.height // 10))
            self.assertGreater(green, red, "The closed flap must show its olive cover, not the burgundy lining")
        page.locator(".seal").tap()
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
        page = self.page()
        endpoint = self.url + "fixture-invitations"
        def config(route):
            source = (Path(__file__).resolve().parents[1] / "js" / "config.js").read_text(encoding="utf-8")
            import re
            body = re.sub(r"RSVP_ENDPOINT = '[^']*'", f"RSVP_ENDPOINT = '{endpoint}'", source)
            route.fulfill(content_type="text/javascript", body=body)
        page.route("**/js/config.js", config)
        captured = []
        def save(route):
            captured.append(route.request.post_data)
            route.fulfill(json={"ok": len(captured) == 2})
        page.route(endpoint, save)
        page.reload()
        page.locator(".intro__enter").tap()
        expect(page.locator("#intro")).to_be_hidden()
        expect(page.locator("#address-dialog")).to_be_hidden()
        page.locator(".address-link").tap()
        page.locator(".seal").tap()
        page.locator(".rsvp-submit").click()
        expect(page.locator("#rsvp-name")).to_be_focused()
        self.assertEqual(captured, [])
        page.get_by_placeholder("Your name(s)", exact=True).fill("Example household")
        page.get_by_placeholder("Street address, apartment/unit, city, state/province, postal code, country").fill("12 Example St, Sample City")
        page.get_by_placeholder("Email, WhatsApp, phone, Facebook Messenger, or another preferred contact method (optional)").fill("name@example.org")
        page.get_by_role("button", name="SHARE MY DETAILS", exact=True).click()
        expect(page.locator(".rsvp-error")).to_be_visible()
        expect(page.locator("#rsvp-address")).to_have_value("12 Example St, Sample City")
        expect(page.locator("#menu")).to_be_hidden()
        page.get_by_role("button", name="SHARE MY DETAILS", exact=True).click()
        expect(page.locator(".menu__receipt")).to_be_focused()
        destination = page.locator('#menu a[href="#schedule"]')
        expect(destination).to_be_visible()
        self.assertGreaterEqual(destination.bounding_box()["height"], 44)
        from urllib.parse import parse_qs
        self.assertEqual(parse_qs(captured[-1]), {
            "name": ["Example household"], "address": ["12 Example St, Sample City"], "contact": ["name@example.org"],
        })
        destination.click()
        expect(page.locator("#menu")).to_be_hidden()
        self.assertTrue(page.url.endswith("#schedule"))

    def test_letter_deep_link_requires_activation_and_supports_keyboard(self):
        page = self.page(1440, 900, "#letter")
        expect(page.locator("#address-dialog")).to_be_hidden()
        page.locator(".doors-btn").focus()
        page.keyboard.press("Tab")
        # A visible monogram is also focusable when #letter has scrolled the page.
        if page.locator(".topbar__monogram").evaluate("e=>e===document.activeElement"):
            page.keyboard.press("Tab")
        expect(page.locator(".menu-btn")).to_be_focused()
        page.locator(".address-link").press("Enter")
        expect(page.locator(".envelope")).to_have_attribute("data-open", "false")
        page.locator(".envelope__flap").press("Space")
        expect(page.locator(".envelope")).to_have_attribute("data-open", "true")
        page.keyboard.press("Escape")
        expect(page.locator(".address-link")).to_be_focused()

    def test_reduced_motion_opens_without_a_spatial_transition(self):
        page = self.page(motion="reduce")
        page.locator(".intro__door").press("Space")
        self.assertEqual(page.locator(".intro__stage").evaluate("e=>getComputedStyle(e).transform"), "none")
        for selector in [".entrance__art", ".entrance__header"]:
            scale = page.locator(selector).evaluate("e => e.getBoundingClientRect().width / e.offsetWidth")
            self.assertAlmostEqual(scale, 1, delta=.01)
        expect(page.locator("#intro")).to_be_hidden()
        page.locator(".address-link").click()
        expect(page.locator(".envelope")).to_have_attribute("data-open", "false")
        page.locator(".seal").press("Enter")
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
