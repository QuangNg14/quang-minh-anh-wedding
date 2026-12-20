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

    def unlock(self, page):
        page.locator("#guest-password").fill(os.environ["WEDDING_PASSWORD"])
        page.locator(".access button").click()
        expect(page.locator(".access")).to_have_count(0)

    def page(self, width=390, height=844, query="", motion="no-preference", *, locked=False):
        page = self.browser.new_page(viewport={"width": width, "height": height}, reduced_motion=motion, has_touch=width < 800)
        self.addCleanup(page.close)
        # A failed fixture must never fall through to the real guest-address receiver.
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(self.url) else route.abort())
        page.goto(self.url + query)
        if locked:
            return page
        self.unlock(page)
        page.wait_for_function("window.__siteReady === true")
        page.evaluate("document.fonts.ready")
        return page


class GuestMotion(BrowserCase):
    def test_share_image_is_available_before_unlock(self):
        page = self.page(locked=True)
        site = "https://quangandminhanh.com/"
        image = page.locator('meta[property="og:image"]').get_attribute("content")
        self.assertTrue(image.startswith(site))
        expect(page.locator('meta[name="twitter:image"]')).to_have_attribute("content", image)
        expect(page.locator('meta[name="twitter:card"]')).to_have_attribute("content", "summary_large_image")
        response = page.request.get(self.url + image.removeprefix(site))
        self.assertEqual(response.headers["content-type"], "image/jpeg")
        with Image.open(io.BytesIO(response.body())) as preview:
            self.assertEqual(preview.size, (1200, 630))
            self.assertFalse(preview.getexif())
            for axis, pixels in zip(("width", "height"), preview.size):
                expect(page.locator(f'meta[property="og:image:{axis}"]')).to_have_attribute("content", str(pixels))

    def test_password_protects_direct_links_and_rejects_wrong_entries(self):
        page = self.page(query="?intro=0#schedule", locked=True)
        downloads = []
        page.on("request", lambda request: downloads.append(request.url) if request.url.endswith("/invitation.bin") else None)
        field = page.locator("#guest-password")
        expect(field).to_have_accessible_name("Password")
        with page.expect_request("**/assets/invitation.bin"):
            field.fill("wrong-password")
        field.press("Enter")
        expect(page.get_by_role("alert")).to_contain_text("try again")
        expect(page.locator("#main, #intro")).to_have_count(0)
        self.unlock(page)
        self.assertEqual(downloads, [self.url + "assets/invitation.bin"])
        expect(page.locator("#main")).to_be_focused()
        expect(page.locator("#schedule")).to_be_in_viewport()
        page.evaluate("document.fonts.ready")
        self.assertAlmostEqual(page.locator("#schedule").bounding_box()["y"],
                               page.evaluate("parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop)"), delta=2)
        expect(page.locator(".weekend-item")).to_have_count(2)
        expect(page.locator(".weekend-item").first).to_contain_text("Welcome Brunch")
        expect(page.locator(".weekend-item").last).to_contain_text("4:00 PM · Vow Ceremony")
        expect(page.locator(".faq details")).to_have_count(8)
        expect(page.locator(".doors-btn")).to_have_text("RETURN")
        expect(page.locator(".footer__replay")).to_have_text("RETURN")
        self.assertEqual(page.locator(".footer__names").inner_text().splitlines(), ["QUANG & MINH ANH", "DECEMBER 19, 2027"])
        expect(page.locator("#schedule-title")).to_have_text("Wedding Events")
        expect(page.locator('#menu a[href="#schedule"]')).to_have_text("Wedding Events")
        venue, address = page.locator(".weekend-item__meta").first.inner_text().splitlines()
        self.assertTrue(venue.endswith("Residence") and address.strip())
        page.locator(".footer__replay").click()
        expect(page.locator(".intro__door")).to_be_focused()

    def test_stationery_bands_and_story_photo_layout(self):
        for width in (320, 390, 960, 1440):
            with self.subTest(width=width):
                page = self.page(width, 900, "?intro=0", motion="reduce")
                bands = page.locator("main > section:not(.entrance), main > footer")
                viewport = page.evaluate("document.documentElement.clientWidth")
                for band in bands.all():
                    box = band.bounding_box()
                    self.assertAlmostEqual(box["x"], 0, delta=1)
                    self.assertAlmostEqual(box["width"], viewport, delta=1)
                self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), viewport)
                self.assertTrue(page.locator("#countdown").evaluate("e => e.scrollWidth <= e.clientWidth"))

                expect(page.locator('#travel, #explore, .travel-guide, a[href="#travel"], a[href="#explore"]')).to_have_count(0)
                self.assertNotIn("gradient", page.locator("body").evaluate("e => getComputedStyle(e).backgroundImage"))
                for heading in ("#story-title", "#schedule-title", ".faq h2", ".footer__title"):
                    self.assertIn("WindSong", page.locator(heading).evaluate("e => getComputedStyle(e).fontFamily"))
                expect(page.locator(".faq")).to_have_css("background-color", page.locator(".story").evaluate("e => getComputedStyle(e).backgroundColor"))
                date_font = page.locator(".weekend-item h3").first.evaluate("e => getComputedStyle(e).fontFamily")
                self.assertIn("Cormorant SC", date_font)
                for selector in (".moment__title", ".countdown__title", ".topbar__monogram", ".menu__list a"):
                    expect(page.locator(selector).first).to_have_css("font-family", date_font)
                page.locator(".menu-btn").click()
                self.assertTrue(page.locator(".menu__list a").evaluate_all("""links => links.every(link =>
                    link.clientHeight < 2 * parseFloat(getComputedStyle(link).lineHeight) && link.scrollWidth <= link.clientWidth)"""))
                page.locator(".menu__close").click()

                camera = page.locator(".story__media").bounding_box()
                text = page.locator(".moment:visible").bounding_box()
                if width < 960:
                    self.assertGreaterEqual(text["y"], camera["y"] + camera["height"])
                else:
                    self.assertGreater(text["x"], camera["x"] + camera["width"])
                    self.assertLess(text["y"], camera["y"] + camera["height"])

                first, second = [item.bounding_box() for item in page.locator(".weekend-item").all()]
                if width < 960:
                    self.assertGreaterEqual(second["y"], first["y"] + first["height"] - 1)
                else:
                    self.assertAlmostEqual(first["y"], second["y"], delta=1)
                    self.assertGreater(second["x"], first["x"] + first["width"])

    def test_camera_print_and_matching_text_follow_navigation(self):
        page = self.page(390, 844, "?intro=0")
        dots = page.locator(".story-dots button")
        photo = page.locator(".story-camera__slot .polaroid:visible")
        moment = page.locator(".moment:visible")
        camera = page.locator(".story-camera__body")
        expect(dots).to_have_count(5)
        camera.evaluate("e => e.decode()")
        expect(page.locator(".polaroid__caption")).to_have_count(0)
        sources = set()
        dates = ["2019", "2021–2025", "2025", "2026", "DECEMBER 2027"]
        for i, dot in enumerate(dots.all()):
            dot.click()
            expect(dot).to_have_attribute("aria-current", "true")
            expect(moment).to_have_count(1)
            expect(moment.locator(".moment__date")).to_have_text(dates[i])
            if i == 2:
                expect(moment.locator(".moment__text em")).to_have_text("yes")
                expect(moment.locator(".moment__text em")).to_have_css("font-style", "italic")
            if i == 4:
                expect(moment.locator(".moment__date")).to_have_css("color", "rgb(142, 101, 11)")
                expect(moment.locator("h3")).to_have_css("color", "rgb(142, 101, 11)")
            else:
                expect(moment.locator("h3")).to_have_css("color", "rgb(95, 107, 58)" if i in (2, 3) else "rgb(86, 14, 40)")
            expect(photo).to_have_count(1)
            expect(dot).to_have_attribute("aria-label", "Show " + moment.locator("h3").inner_text())
            sources.add(photo.locator("img").get_attribute("src"))
            img = photo.locator("img")
            img.evaluate("el => el.decode()")
            box = img.bounding_box()
            self.assertAlmostEqual(box["width"] / box["height"], .75, delta=.01)
            base = photo.evaluate("e => parseFloat(getComputedStyle(e).paddingBottom) / e.offsetHeight")
            self.assertAlmostEqual(base, .21, delta=.02)
            self.assertEqual(img.evaluate("el => getComputedStyle(el).objectFit"), "cover")
        self.assertEqual(len(sources), 5)
        dots.last.press("ArrowRight")
        expect(dots.first).to_be_focused()
        page.get_by_role("button", name="Previous milestone").click()
        expect(dots.last).to_have_attribute("aria-current", "true")
        page.get_by_role("button", name="Next milestone").click()
        before = camera.bounding_box()

        def visible_fraction(progress):
            return photo.evaluate("""(e, progress) => {
                const print = e.getAnimations().find(a => a.animationName === 'print-photo');
                print.pause();
                print.currentTime = progress * print.effect.getTiming().duration;
                const rect = e.getBoundingClientRect();
                return (e.parentElement.getBoundingClientRect().bottom - rect.top) / rect.height;
            }""", progress)

        for step in range(5):
            for progress in ((step + 0.1) / 5, (step + 0.9) / 5):
                self.assertAlmostEqual(visible_fraction(progress), step / 5, delta=.01)
        self.assertAlmostEqual(visible_fraction(1), 1, delta=.01)
        self.assertEqual(before, camera.bounding_box())
        page.emulate_media(reduced_motion="reduce")
        dots.nth(1).click()
        self.assertFalse(photo.evaluate("e => e.getAnimations().some(a => a.animationName === 'print-photo')"))
        photo.click()
        expect(page.locator(".lightbox img")).to_have_attribute("src", photo.get_attribute("data-full"))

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

    def test_doors_swing_before_camera_passes_through_to_portrait(self):
        for width, height in [(390, 844), (1440, 900)]:
            with self.subTest(width=width):
                page = self.page(width, height)
                page.evaluate("""() => {
                    const el = s => document.querySelector(s);
                    const scale = s => el(s).getBoundingClientRect().width / el(s).offsetWidth;
                    const sample = () => ({
                        art: scale('.entrance__art'), text: scale('.entrance__header'),
                        frame: el('.intro__frame').getBoundingClientRect().width,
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
                expect(page.locator("#intro")).to_be_hidden(timeout=7000)
                samples = page.evaluate("samples")
                initial = samples[0]
                self.assertGreater(initial["art"], 1.1)
                self.assertGreater(initial["text"], 1.1)
                self.assertLess(abs(samples[-1]["art"] - 1), 0.01)
                self.assertTrue(all(b["art"] <= a["art"] + .002 for a, b in zip(samples, samples[1:])))
                self.assertTrue(all(abs(s["text"] - s["art"]) < .01 for s in samples))
                opening = [s for s in samples if s["frame"] and s["left"] * s["right"] < -.1]
                self.assertTrue(any(abs(s["frame"] - initial["frame"]) < 1 and s["facade"] > .99 for s in opening))
                self.assertTrue(any(s["frame"] > 2 * initial["frame"] and .1 < s["facade"] < .9 for s in opening))
                self.assertTrue(all(not s["deadLink"] for s in opening))
                expect(page.locator("#main")).to_be_focused()
                page.locator(".address-link").click()
                expect(page.locator("#address-dialog")).to_be_visible()
                page.close()

    def test_title_is_drawn_along_pen_strokes_before_the_detail_lines(self):
        page = self.page()
        page.locator(".intro__enter").tap()
        page.evaluate("""() => {
            const strokes = document.querySelectorAll('#pen-trail path');
            const lines = document.querySelectorAll('.entrance__header > *');
            window.inkSequence = [...strokes, ...lines, document.querySelector('.handwriting__ink')]
                .flatMap(el => el.getAnimations());
            inkSequence.forEach(a => a.pause());
        }""")
        expect(page.locator("#intro")).to_be_hidden(timeout=7000)
        page.add_style_tag(content=".handwriting {background: white}")
        def ink_at(ms):
            page.evaluate("t => inkSequence.forEach(a => a.currentTime = t)", ms)
            with Image.open(io.BytesIO(page.locator(".handwriting").screenshot())) as image:
                ink = image.convert("L").point(lambda value: 255 if value < 170 else 0)
                return ink.histogram()[255], ink.getbbox()

        blank, _ = ink_at(4000)
        partial, first_s = ink_at(4380)
        first_word, word_box = ink_at(5290)
        all_words, _ = ink_at(7850)
        self.assertLess(blank, partial)
        self.assertLess(partial, first_word)
        self.assertLess(first_word, all_words * .55)
        # The capital S curls back left; a left-to-right rectangular wipe cannot do this.
        self.assertLess(word_box[0], first_s[0] - 3)
        self.assertGreater(word_box[2], first_s[2] + 8)
        opacity = "e=>Number(getComputedStyle(e).opacity)"
        self.assertGreater(page.locator(".hero__names").evaluate(opacity), 0)
        self.assertEqual(page.locator(".hero__meta").evaluate(opacity), 0)
        ink_at(8800)
        opacities = [page.locator(s).evaluate(opacity) for s in [".hero__names", ".hero__meta", ".hero__place", ".hero__note"]]
        self.assertGreater(opacities[0], opacities[2])
        self.assertGreater(opacities[2], opacities[3])
        ink_at(9500)
        self.assertEqual(page.locator(".hero__note").evaluate(opacity), 1)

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
            (1440, 812, "no-preference"),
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
                const title = document.querySelector('.handwriting__ink').getBoundingClientRect();
                const headsBottom = imgTop + scaledH * .72;
                const responseTop = document.querySelector('.entrance__response p').getBoundingClientRect().top;
                return { finialTop, noteBottom, headsBottom, responseTop, titleFits: title.left >= 0 && title.right <= innerWidth };
            }""")
            self.assertTrue(geom["titleFits"], f"Save The Date clipped at {vw}x{vh}")
            self.assertGreater(geom["responseTop"], geom["headsBottom"], f"Invitation covers faces at {vw}x{vh}")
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
        page.route("**/js/main.js*", lambda route: held.append(route))
        page.goto(self.url, wait_until="commit")
        self.unlock(page)
        page.wait_for_function("document.querySelector('.intro__enter') !== null")
        page.locator(".intro__enter").tap()
        expect(page.locator("#intro.is-opening")).to_be_visible(timeout=800)
        self.assertFalse(page.locator("audio").evaluate("e => e.paused"))
        held.pop().continue_()
        expect(page.locator("#intro")).to_be_hidden(timeout=8000)
        expect(page.locator("#main")).to_be_focused()
        page.locator(".address-link").tap()
        expect(page.locator("#address-dialog")).to_be_visible()

    def test_late_module_does_not_close_the_gate_after_static_fallback(self):
        page = self.browser.new_page()
        self.addCleanup(page.close)
        held = []
        page.route("**/js/main.js*", lambda route: held.append(route))
        page.goto(self.url, wait_until="commit")
        self.unlock(page)
        page.wait_for_timeout(2850)
        expect(page.locator("#intro")).to_be_visible()
        page.locator(".intro__enter").press("Enter")
        expect(page.locator("#intro")).to_be_hidden(timeout=8000)
        expect(page.locator(".address-offline")).to_be_visible()
        held.pop().continue_()
        page.wait_for_function("window.__siteReady === true")
        expect(page.locator("#intro")).to_be_hidden(timeout=500)
        page.locator(".address-link").click()
        expect(page.locator("#address-dialog")).to_be_visible()

    def test_seal_lifts_to_reveal_embossing_before_the_liner(self):
        page = self.page(query="?intro=0")
        page.locator(".address-link").tap()
        page.locator(".envelope-stage").evaluate("e => Promise.all(e.getAnimations().map(a => a.finished))")
        page.locator(".seal").tap()
        page.locator(".envelope").evaluate("""async e => {
            await new Promise(requestAnimationFrame);
            for (const animation of e.getAnimations({subtree: true})) {
                animation.pause();
                animation.currentTime = 325;
            }
        }""")
        expect(page.locator(".seal")).to_be_hidden()
        expect(page.locator(".envelope__flap-back")).to_have_css("opacity", "0")
        with Image.open(io.BytesIO(page.locator(".envelope__flap-front").screenshot())) as flap:
            # Only the floral relief beneath the wax, clear of the flap edge and its shadow.
            w, h = flap.size
            center = flap.crop((.456 * w, .81 * h, .544 * w, .94 * h)).convert("L")
            dark, light = center.getextrema()
            self.assertGreater(light - dark, 45, "The exposed center looks like blank paper")

    def test_mobile_navigation_and_open_envelope_fit(self):
        page = self.page(query="?intro=0")
        right_gap = page.evaluate("""() => document.querySelector('.topbar').getBoundingClientRect().right -
            document.querySelector('.menu-btn').getBoundingClientRect().right""")
        self.assertAlmostEqual(right_gap, 0, delta=2)
        page.locator(".address-link").tap()
        envelope = page.locator(".envelope")
        expect(page.locator(".seal")).to_be_visible()
        page.locator(".envelope-stage").evaluate("async e => Promise.all(e.getAnimations().map(a => a.finished))")
        expect(envelope).to_have_attribute("data-open", "false")
        self.assertTrue(page.locator("#invite-card").evaluate("e => e.inert"))
        with Image.open(io.BytesIO(envelope.screenshot())) as closed:
            red, green, _ = closed.convert("RGB").getpixel((closed.width // 2, closed.height // 10))
            self.assertGreater(green, red, "The closed flap must show its olive cover, not the burgundy lining")
        page.locator(".seal").tap()
        expect(envelope).to_have_attribute("data-open", "true")
        envelope.evaluate("""async e => {
            await new Promise(requestAnimationFrame);
            for (const animation of e.getAnimations({subtree:true})) {
                animation.pause();
                animation.currentTime = 1250;
            }
        }""")
        expect(page.locator(".envelope__flap-back")).to_be_in_viewport()
        expect(page.locator(".envelope__flap-back")).to_have_css("opacity", "1")
        self.assertEqual(page.locator("#invite-card").evaluate("el => getComputedStyle(el).opacity"), "0")
        envelope.evaluate("""async e => { await new Promise(requestAnimationFrame);
            await Promise.all(e.getAnimations({subtree:true}).map(a => {
                a.play();
                return a.finished;
            })); }""")
        dialog = page.locator("#address-dialog")
        self.assertEqual(dialog.evaluate("e => e.scrollWidth - e.clientWidth"), 0)
        expect(page.locator(".envelope__pocket")).to_be_hidden()
        card = page.locator(".rsvp-card")
        dismiss = page.get_by_role("button", name="Close address envelope")
        card_bounds, dismiss_bounds = card.bounding_box(), dismiss.bounding_box()
        self.assertGreater(dismiss_bounds["y"], card_bounds["y"])
        self.assertLess(dismiss_bounds["x"] + dismiss_bounds["width"], card_bounds["x"] + card_bounds["width"])
        self.assertGreater(card.bounding_box()["width"], 390 * .93)
        self.assertTrue(card.evaluate("""e => e.scrollHeight <= e.clientHeight + 1 &&
            e.getBoundingClientRect().height >= e.querySelector('form').getBoundingClientRect().height"""))
        expect(page.locator("#rsvp-email, #rsvp-phone, #phone-help")).to_have_count(0)
        for control in ["#rsvp-name", "#rsvp-address", "#rsvp-contact", ".rsvp-submit"]:
            page.locator(control).scroll_into_view_if_needed()
            self.assertTrue(page.locator(control).evaluate("""e => {
                const r=e.getBoundingClientRect();
                return [r.left+8,r.right-8].every(x => e.contains(document.elementFromPoint(x,r.y+r.height/2)));
            }"""), control)
        signature = page.locator(".letter__signature")
        signature.scroll_into_view_if_needed()
        expect(signature).to_be_in_viewport(ratio=1)
        self.assertGreater(dialog.evaluate("e => e.scrollTop"), 0)
        self.assertEqual(card.evaluate("e => e.scrollTop"), 0)
        dismiss.tap()
        expect(page.locator(".address-link")).to_be_focused()

    def letter_with_local_receiver(self, width=390, height=844, motion="no-preference", *, endpoint=None):
        page = self.page(width, height, "?intro=0", motion)
        endpoint = endpoint or self.url + "fixture-invitations"
        def config(route):
            source = (Path(__file__).resolve().parents[1] / "js" / "config.js").read_text(encoding="utf-8")
            import re
            body = re.sub(r"RSVP_ENDPOINT = '[^']*'", f"RSVP_ENDPOINT = '{endpoint}'", source)
            route.fulfill(content_type="text/javascript", body=body)
        page.route("**/js/config.js", config)
        pending = []
        page.route(endpoint, lambda route: pending.append(route))
        page.reload()
        self.unlock(page)
        page.wait_for_function("window.__siteReady === true")
        return page, pending

    def test_details_form_opens_navigation_only_after_storage_acknowledges(self):
        page, pending = self.letter_with_local_receiver()
        expect(page.locator("#intro")).to_be_hidden()
        expect(page.locator("#address-dialog")).to_be_hidden()
        page.locator(".address-link").tap()
        page.locator(".seal").tap()
        page.locator(".rsvp-submit").click()
        expect(page.locator("#rsvp-name")).to_be_focused()
        self.assertEqual(pending, [])
        page.get_by_placeholder("Your name(s)", exact=True).fill("Example household")
        page.get_by_placeholder("Street address, apartment/unit, city, state/province, postal code, country").fill("12 Example St, Sample City")
        page.locator("#rsvp-contact").fill("WhatsApp")
        page.get_by_role("button", name="SHARE MY DETAILS", exact=True).click()
        expect(page.locator(".rsvp-submit")).to_be_disabled()
        expect(page.locator(".envelope")).to_have_attribute("data-open", "true")
        pending.pop().fulfill(json={"ok": False})
        expect(page.locator(".rsvp-error")).to_be_visible()
        expect(page.locator("#rsvp-address")).to_have_value("12 Example St, Sample City")
        expect(page.locator("#menu")).to_be_hidden()
        page.get_by_role("button", name="SHARE MY DETAILS", exact=True).click()
        expect(page.locator(".rsvp-submit")).to_be_disabled()
        page.evaluate("""() => {
            const el = s => document.querySelector(s), envelope = el('.envelope');
            window.sealing = [];
            let returnedAt;
            function sample() {
                if (envelope.hasAttribute('data-returning')) {
                    const pocket = el('.envelope__pocket'), flap = el('.envelope__flap');
                    returnedAt ??= performance.now();
                    sealing.push({
                        elapsed: performance.now() - returnedAt,
                        pocket: parseFloat(getComputedStyle(pocket).translate.split(' ')[1]) || 0,
                        hinge: new DOMMatrixReadOnly(getComputedStyle(flap).transform).m22,
                        paper: el('#invite-card').getBoundingClientRect().height,
                        tucked: el('#invite-card').getBoundingClientRect().bottom > pocket.getBoundingClientRect().top &&
                                el('#invite-card').getBoundingClientRect().top < pocket.getBoundingClientRect().top,
                        wax: +getComputedStyle(el('.seal')).opacity,
                        onScreen: pocket.getBoundingClientRect().top < innerHeight &&
                                  pocket.getBoundingClientRect().bottom > 0
                    });
                }
                if (el('#address-dialog').open) requestAnimationFrame(sample);
            }
            sample();
        }""")
        request = pending.pop()
        body = request.request.post_data
        request.fulfill(json={"ok": True})
        expect(page.locator(".menu__receipt")).to_be_focused()
        frames = page.evaluate("sealing")
        self.assertTrue(any(f["pocket"] > 4 and f["paper"] > 24 and f["onScreen"] and f["tucked"] for f in frames))
        self.assertTrue(any(-.85 < f["hinge"] < .85 and f["onScreen"] for f in frames))
        self.assertTrue(any(f["wax"] > .95 and f["hinge"] > .95 and f["paper"] < 2 and f["onScreen"] for f in frames))
        # The wax stays off until it is pressed at 1.05s; WebKit once flashed it in through the base transition.
        self.assertTrue(all(f["wax"] < .05 for f in frames if f["elapsed"] < 900))
        destination = page.locator('#menu a[href="#schedule"]')
        expect(destination).to_be_visible()
        self.assertGreaterEqual(destination.bounding_box()["height"], 44)
        from urllib.parse import parse_qs
        self.assertEqual(parse_qs(body), {
            "name": ["Example household"], "address": ["12 Example St, Sample City"],
            "contact": ["Digital: WhatsApp"],
        })
        destination.click()
        expect(page.locator("#menu")).to_be_hidden()
        self.assertTrue(page.url.endswith("#schedule"))

    def test_interrupted_submission_never_closes_a_reopened_draft(self):
        for interrupt in ("pending", "returning"):
            with self.subTest(interrupt=interrupt):
                page, pending = self.letter_with_local_receiver(1024, 700)
                page.locator(".address-link").click()
                page.locator(".seal").press("Space")
                page.locator("#rsvp-name").fill("Test household")
                page.locator("#rsvp-address").fill("First address")
                page.locator(".rsvp-submit").click()
                expect(page.locator(".rsvp-submit")).to_be_disabled()
                if interrupt == "returning":
                    pending.pop().fulfill(json={"ok": True})
                    expect(page.locator(".envelope[data-returning]")).to_be_visible()
                page.keyboard.press("Escape")
                expect(page.locator(".address-link")).to_be_focused()
                page.locator(".address-link").click()
                expect(page.locator(".envelope")).to_have_attribute("data-open", "false")
                page.locator(".seal").press("Enter")
                field = page.locator("#rsvp-address")
                expect(field).to_have_value("First address" if interrupt == "pending" else "")
                field.fill("A new draft")
                if pending:
                    pending.pop().fulfill(json={"ok": True})
                expect(page.locator(".rsvp-submit")).to_be_enabled()
                expect(field).to_have_value("A new draft")
                expect(field).to_be_focused()
                expect(page.locator("#menu")).to_be_hidden()
                page.close()

    def test_short_viewport_reduced_motion_submission(self):
        page, pending = self.letter_with_local_receiver(640, 320, "reduce")
        page.locator(".address-link").click()
        page.locator(".seal").press("Enter")
        page.locator("#rsvp-name").fill("Test household")
        for field in ("address", "contact"):
            self.assertFalse(page.locator(f"#rsvp-{field}").evaluate("e => e.required"))
            expect(page.get_by_label("optional").and_(page.locator(f"#rsvp-{field}"))).to_have_count(1)
        page.locator(".rsvp-submit").click()
        expect(page.locator(".rsvp-submit")).to_be_disabled()
        page.evaluate("""() => {
            window.returnMotion = [];
            document.querySelector('.envelope').addEventListener('animationstart', e => returnMotion.push(e.animationName));
            document.querySelector('.envelope').addEventListener('transitionrun', e => {
                if (['transform', 'translate', 'grid-template-rows', 'clip-path'].includes(e.propertyName)) returnMotion.push(e.propertyName);
            });
        }""")
        request = pending.pop()
        from urllib.parse import parse_qs
        self.assertEqual(parse_qs(request.request.post_data, keep_blank_values=True), {
            "name": ["Test household"]})
        request.fulfill(json={"ok": True})
        expect(page.locator(".menu__receipt")).to_be_focused()
        self.assertEqual(page.evaluate("returnMotion"), [])

    def test_digital_delivery_satisfies_legacy_google_receiver(self):
        from urllib.parse import parse_qs
        page, pending = self.letter_with_local_receiver(motion="reduce", endpoint="https://script.google.com/macros/s/local-fixture/exec")
        page.locator(".address-link").tap()
        page.locator(".seal").tap()
        page.locator("#rsvp-name").fill("Test household")
        page.locator("#rsvp-contact").fill("WhatsApp")
        page.locator(".rsvp-submit").click()
        expect(page.locator(".rsvp-submit")).to_be_disabled()
        route = pending.pop()
        self.assertEqual(route.request.method, "POST")
        self.assertTrue(route.request.headers["content-type"].startswith("application/x-www-form-urlencoded"))
        fields = parse_qs(route.request.post_data, keep_blank_values=True)
        self.assertEqual(fields, {"name": ["Test household"], "address": ["Not provided"],
                                  "contact": ["Digital: WhatsApp"]})
        # The existing Apps Script rejects requests missing either name or address.
        route.fulfill(json={"ok": all(fields.get(key, [""])[0].strip() for key in ("name", "address"))})
        expect(page.locator(".menu__receipt")).to_be_focused()

    def test_letter_deep_link_requires_activation_and_supports_keyboard(self):
        page = self.page(1440, 900, "#letter")
        expect(page.locator("#address-dialog")).to_be_hidden()
        page.locator(".doors-btn").focus()
        page.keyboard.press("Tab")
        # A visible monogram is also focusable when #letter has scrolled the page.
        if page.locator(".topbar__monogram").evaluate("e=>e===document.activeElement"):
            page.keyboard.press("Tab")
        expect(page.get_by_role("button", name="Background music")).to_be_focused()
        page.keyboard.press("Tab")
        expect(page.locator(".menu-btn")).to_be_focused()
        page.locator(".address-link").press("Enter")
        expect(page.locator(".envelope")).to_have_attribute("data-open", "false")
        # The sealed envelope has no close button; focus starts on the dialog, Tab reaches the flap, Escape closes.
        dismiss = page.get_by_role("button", name="Close address envelope")
        expect(dismiss).to_be_hidden()
        expect(page.locator("#address-dialog")).to_be_focused()
        page.keyboard.press("Tab")
        expect(page.locator(".envelope__flap")).to_be_focused()
        page.keyboard.press("Escape")
        expect(page.locator("#address-dialog")).to_be_hidden()
        expect(page.locator(".address-link")).to_be_focused()
        page.locator(".address-link").press("Enter")
        page.locator(".envelope__flap").press("Space")
        expect(page.locator(".envelope")).to_have_attribute("data-open", "true")
        expect(dismiss).to_be_visible()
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
        faq = page.locator(".faq details").first
        faq.locator("summary").click(timeout=5000)
        faq.locator(".js-open-letter-link").click()
        expect(page.locator("#address-dialog")).to_be_visible()


if __name__ == "__main__":
    unittest.main()
