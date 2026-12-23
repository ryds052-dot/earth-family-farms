import io
import re
from contextlib import redirect_stdout
import unittest
from datetime import date, timedelta
from html.parser import HTMLParser
from unittest.mock import patch
from urllib.parse import urlsplit

from app import app


class SiteRouteTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def test_homepage_and_investor_pages_render(self):
        for path in ("/", "/invest", "/estate-parcels"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_retired_pages_redirect_instead_of_crashing(self):
        expected = {
            "/experiences": "/#walk",
            "/stays": "/#viewings",
            "/harvest": "/#land",
            "/wholesale": "/#land",
            "/vitals": "/#land",
        }
        for path, target in expected.items():
            for method in (self.client.get, self.client.post):
                with self.subTest(path=path, method=method.__name__):
                    response = method(path)
                    self.assertEqual(response.status_code, 301)
                    self.assertTrue(response.headers["Location"].endswith(target))

    def test_homepage_media_resolves(self):
        html = self.client.get("/").get_data(as_text=True)
        references = set(re.findall(r"/static/estate/[\w./-]+\.(?:avif|mp4|webm|js|css|woff2)", html))
        for name in ("estate-hero-720", "estate-hero-1080", "world-loop-720", "world-loop-1080"):
            for ext in ("mp4", "webm"):
                references.add(f"/static/estate/media/{name}.{ext}")
        self.assertIn("/static/estate/media/estate-poster-1280.avif", references)
        for reference in sorted(references):
            with self.subTest(reference=reference):
                response = self.client.get(reference, buffered=False)
                self.assertEqual(response.status_code, 200)
                response.close()

    def test_cta_beacon_accepts_known_events_only(self):
        out = io.StringIO()
        with redirect_stdout(out):
            response = self.client.post("/e", json={"e": "whatsapp", "k": "plan", "p": "/", "r": "https://l.instagram.com/x?u=1"})
        self.assertEqual(response.status_code, 204)
        self.assertIn('"ref": "l.instagram.com"', out.getvalue())
        self.assertNotIn("u=1", out.getvalue())
        self.assertEqual(self.client.post("/e", json={"e": "anything"}).status_code, 204)
        self.assertEqual(self.client.post("/e", data="not json").status_code, 204)

    def test_robots_and_sitemap_use_production_domain(self):
        robots = self.client.get("/robots.txt").get_data(as_text=True)
        self.assertIn("Sitemap: https://earth-family-farms.vercel.app/sitemap.xml", robots)
        sitemap = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("<loc>https://earth-family-farms.vercel.app/</loc>", sitemap)
        home = self.client.get("/").get_data(as_text=True)
        self.assertIn('rel="canonical" href="https://earth-family-farms.vercel.app/"', home)

    def test_secondary_page_stylesheets_resolve(self):
        html = self.client.get("/invest").get_data(as_text=True)
        hrefs = re.findall(r'href="(/static/[^"]+\.css[^"]*)"', html)
        self.assertTrue(hrefs)
        for href in hrefs:
            with self.subTest(href=href):
                self.assertNotIn("%3F", href)
                self.assertEqual(self.client.get(href.split("?")[0]).status_code, 200)

    def test_investor_scenario_is_labeled_and_dynamically_configured(self):
        response = self.client.get("/invest")
        self.assertIn(b"Illustrative scenario only", response.data)
        self.assertIn(b"data-invest-calculator", response.data)
        self.assertIn(b"data-land-price=\"100000\"", response.data)
        self.assertIn(b"Verify", response.data)

    def test_investor_inquiry_validates_and_hands_off_to_concierge(self):
        response = self.client.post(
            "/invest",
            data={
                "name": "Investor",
                "email": "investor@example.com",
                "phone": "+1 876 555 0100",
                "acres": "4",
                "development_use": "permaculture",
                "request_type": "memorandum",
                "consent": "yes",
            },
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("wa.me/18765206119", response.headers["Location"])
        self.assertIn("4%20acre", response.headers["Location"])
        self.assertIn("Permaculture%20Venture", response.headers["Location"])

    def test_investor_inquiry_rejects_invalid_acreage_or_missing_consent(self):
        response = self.client.post(
            "/invest",
            data={
                "name": "Investor",
                "email": "investor@example.com",
                "phone": "+1 876 555 0100",
                "acres": "11",
                "development_use": "eco-villa",
                "request_type": "memorandum",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"between 1 and 10 acres", response.data)
        self.assertIn(b"understand the simulator uses illustrative assumptions", response.data)

    def test_demo_rejects_unknown_villa(self):
        self.assertEqual(self.client.get("/demo/unknown-villa").status_code, 404)

    def test_demo_rejects_invalid_date_range(self):
        response = self.client.post(
            "/demo/upful",
            data={
                "guest_name": "Guest",
                "checkin": (date.today() + timedelta(days=3)).isoformat(),
                "checkout": (date.today() + timedelta(days=2)).isoformat(),
                "guests": "2 Adults",
                "upsell": "Decide Upon Arrival",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Check-out must be after check-in", response.data)

    def test_demo_creates_encoded_booking_handoff(self):
        checkin = date.today() + timedelta(days=3)
        checkout = checkin + timedelta(days=2)
        response = self.client.post(
            "/demo/upful",
            data={
                "guest_name": "Guest Name",
                "checkin": checkin.isoformat(),
                "checkout": checkout.isoformat(),
                "guests": "2 Adults",
                "upsell": "Decide Upon Arrival",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Dates Ready to Lock In, Guest Name", response.data)
        self.assertIn(b"wa.me/18766031396", response.data)


if __name__ == "__main__":
    unittest.main()
