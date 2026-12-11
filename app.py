import urllib.request
import json
import os
import html
import urllib.request
import json
import os
import logging
import urllib.request
import json
import os
import os
import urllib.request
import json
import os
import re
import urllib.request
import json
import os
import urllib.parse
import urllib.request
import json
import os
from datetime import date
import urllib.request
import json
import os
from decimal import Decimal, InvalidOperation

import urllib.request
import json
import os
from flask import Flask, abort, redirect, render_template, request, send_from_directory, url_for
import urllib.request
import json
import os
import resend
import urllib.request
import json
import os
from resend.exceptions import ResendError

VILLA_PROSPECTS = {
    "upful": {
        "name": "Upful Villa",
        "location": "Treasure Beach, St. Elizabeth",
        "tagline": "Private Beachfront Sanctuary & In-House Culinary Experience",
        "rate": "$450 USD / night",
        "whatsapp": "18766031396",
        "upsell_label": "Select Arrival Meal (Prepared by Chevell)",
        "upsells": [
            "Traditional Curry Goat & Rice and Peas",
            "Fresh Escoveitch Fish & Bammy",
            "Braised Oxtail Dinner",
            "Decide Upon Arrival"
        ]
    },
    "fantasy": {
        "name": "Villas Fantasy & Beachnut",
        "location": "Priory, St. Ann",
        "tagline": "11-Bedroom Gated Private Beachfront Compound",
        "rate": "Custom Group Rate",
        "whatsapp": "18760000000", # Replace with their number or yours for testing
        "upsell_label": "Select Group Concierge Add-Ons",
        "upsells": [
            "Both Villas (11 Bedrooms Total) + Private Chef",
            "Villa Fantasy Only (6 Bedrooms) + Airport Transfer",
            "Beachnut Only (5 Bedrooms)",
            "Standard Villa Rental Only"
        ]
    },
    "prospect": {
        "name": "Prospect Estate & Villas",
        "location": "Ocho Rios, St. Ann",
        "tagline": "Historic 1,000-Acre Oceanfront Luxury Estate",
        "rate": "Estate Tier Pricing",
        "whatsapp": "18760000000",
        "upsell_label": "Add VIP Estate Excursion Package",
        "upsells": [
            "Private ATV & Camel Safari Tour",
            "Full In-Villa Chef & Butler Service",
            "Wedding / Corporate Event Inquiry",
            "Accommodation Only"
        ]
    }
}

BOOKING_PACKAGES = {
    "Queen Cabin ($55/night)",
    "Cannabis & Exotic Fruit Tour ($30/person)",
    "Collier Gully River Hike ($20/person)",
    "Full Sanctuary Package",
}
GUEST_OPTIONS = {"2 Adults", "4-6 Guests", "7+ Guests"}
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_PATTERN = re.compile(r"^[0-9+(). \-]{7,25}$")
CONCIERGE_WHATSAPP = "18765206119"
LAND_PRICE_PER_ACRE_USD = 100000
ANNUAL_LAND_APPRECIATION_PERCENT = 5
INVESTMENT_USES = {
    "eco-villa": {
        "label": "Eco-Villa Retreat",
        "gross_rental_yield_percent": 8,
        "summary": "Illustrative gross bookings against land acquisition basis.",
    },
    "homestead": {
        "label": "Off-Grid Homestead",
        "gross_rental_yield_percent": 5,
        "summary": "Illustrative gross rental income against land acquisition basis.",
    },
    "permaculture": {
        "label": "Permaculture Venture",
        "gross_rental_yield_percent": 4,
        "summary": "Illustrative gross lease income against land acquisition basis.",
    },
}
HARVEST_CROPS = {
    "honey": {
        "name": "Apiary Honey (organic status unverified)",
        "unit": "litres",
        "sample_volume": 120,
        "planning_window": "Sample planning window · Q4–Q1",
    },
    "root-botanicals": {
        "name": "Root Botanicals",
        "unit": "kilograms",
        "sample_volume": 350,
        "planning_window": "Sample planning window · seasonal",
    },
    "breadfruit": {
        "name": "Breadfruit",
        "unit": "kilograms",
        "sample_volume": 600,
        "planning_window": "Sample planning window · Q3–Q4",
    },
    "cacao": {
        "name": "Cacao",
        "unit": "kilograms",
        "sample_volume": 180,
        "planning_window": "Sample planning window · Q1–Q2",
    },
    "seasonal-fruits": {
        "name": "Seasonal Fruits",
        "unit": "kilograms",
        "sample_volume": 450,
        "planning_window": "Sample planning window · varies by crop",
    },
}
BUYER_TYPES = {
    "resort-chef": "Resort / Hotel Chef",
    "boutique-brand": "Boutique Brand",
    "export-distributor": "Export Distributor",
    "other": "Other",
}
INVESTOR_REQUEST_TYPES = {
    "memorandum": "Confidential Offering Memorandum",
    "parcel": "Parcel Reservation Discussion",
}

class EstateFlask(Flask):
    """Long-cache heavy estate media and fonts (they change name or rarely change);
    keep a short cache on scripts and styles so deploys show up quickly."""

    def get_send_file_max_age(self, filename):
        name = (filename or "").replace("\\", "/")
        if "estate/media/" in name or "estate/fonts/" in name:
            return 604800
        return 3600


app = EstateFlask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
app.logger.setLevel(logging.INFO)

resend.api_key = os.environ.get("RESEND_API_KEY")
BOOKING_EMAIL = os.environ.get("BOOKING_EMAIL")
RESEND_FROM_EMAIL = os.environ.get("RESEND_FROM_EMAIL", "onboarding@resend.dev")


def parse_booking_date(value):
    if not value:
        return None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None
    try:
        parsed_date = date.fromisoformat(value)
    except ValueError:
        return None
    return parsed_date


def build_whatsapp_url(message):
    return f"https://wa.me/{CONCIERGE_WHATSAPP}?text={urllib.parse.quote(message)}"


def validate_contact(name, email, phone):
    errors = []
    if (
        not name
        or len(name) > 100
        or any(ord(character) < 32 for character in name)
    ):
        errors.append("Enter a name (up to 100 characters).")
    if len(email) > 254 or not EMAIL_PATTERN.fullmatch(email):
        errors.append("Enter a valid email address.")
    if (
        not PHONE_PATTERN.fullmatch(phone)
        or not any(character.isdigit() for character in phone)
    ):
        errors.append("Enter a valid phone or WhatsApp number.")
    return errors


def get_vitals_demo():
    return {
        "water_output": "1,840",
        "carbon_offset": "2.7",
        "canopy_preservation": "86",
        "temperature": "28",
        "humidity": "78",
        "wind": "12",
    }


def render_whatsapp_error(template, form_data, error, status_code=400, **context):
    return render_template(
        template,
        form_data=form_data,
        error=error,
        **context,
    ), status_code


ESTATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "estate")


@app.route("/")
def home():
    # Livity & The Land: the static estate page (on Vercel, served straight from the CDN by vercel.json).
    response = send_from_directory(ESTATE_DIR, "index.html")
    response.headers["Cache-Control"] = "public, max-age=0, must-revalidate"
    return response


@app.route("/estates")
def estates():
    return redirect(url_for('home'), code=308)

@app.route("/livity")
def livity():
    return redirect(url_for('home'), code=308)


@app.route("/estate-parcels", methods=["GET", "POST"])
@app.route("/invest", methods=["GET", "POST"])
def invest():
    form_data = {
        "name": "",
        "email": "",
        "phone": "",
        "acres": "1",
        "development_use": "eco-villa",
        "request_type": "memorandum",
        "consent": "",
    }
    if request.method == "GET":
        return render_template(
            "invest.html",
            form_data=form_data,
            investment_uses=INVESTMENT_USES,
            land_price_per_acre=LAND_PRICE_PER_ACRE_USD,
            appreciation_percent=ANNUAL_LAND_APPRECIATION_PERCENT,
        )

    form_data.update({
        key: request.form.get(key, "").strip()
        for key in ("name", "email", "phone", "acres", "development_use", "request_type", "consent")
    })
    errors = validate_contact(
        form_data["name"], form_data["email"], form_data["phone"]
    )
    if not re.fullmatch(r"[0-9]{1,2}", form_data["acres"]) or not 1 <= int(
        form_data["acres"] or "0"
    ) <= 10:
        errors.append("Choose between 1 and 10 acres.")
    if form_data["development_use"] not in INVESTMENT_USES:
        errors.append("Select an available development use.")
    if form_data["request_type"] not in INVESTOR_REQUEST_TYPES:
        errors.append("Select a valid inquiry type.")
    if form_data["consent"] != "yes":
        errors.append("Confirm that you understand this is an illustrative, non-binding inquiry.")
    if errors:
        return render_whatsapp_error(
            "invest.html",
            form_data,
            " ".join(errors),
            investment_uses=INVESTMENT_USES,
            land_price_per_acre=LAND_PRICE_PER_ACRE_USD,
            appreciation_percent=ANNUAL_LAND_APPRECIATION_PERCENT,
        )

    use_label = INVESTMENT_USES[form_data["development_use"]]["label"]
    request_label = INVESTOR_REQUEST_TYPES[form_data["request_type"]]
    message = (
        "Earth Family Farms - confidential estate inquiry\n"
        f"Request: {request_label}\n"
        f"Name: {form_data['name']}\n"
        f"Email: {form_data['email']}\n"
        f"Phone / WhatsApp: {form_data['phone']}\n"
        f"Indicative parcel size: {'10+ (minimum 10)' if form_data['acres'] == '10' else form_data['acres']} acre(s)\n"
        f"Intended use: {use_label}\n"
        "Acknowledged illustrative, non-binding scenario."
    )
    log_cta("invest_inquiry", form_data["request_type"], request.path)
    return redirect(build_whatsapp_url(message), code=303)


SITE_URL = os.environ.get("SITE_URL", "https://earth-family-farms.vercel.app").rstrip("/")


@app.context_processor
def inject_site_url():
    return {"site_url": SITE_URL}


def log_cta(event, key="", path="/", ref=""):
    # One JSON line on stdout: readable in Vercel's runtime logs (filter "cta").
    print("cta " + json.dumps({"e": event, "k": key, "p": path, "ref": ref}), flush=True)


@app.route("/robots.txt")
def robots_txt():
    body = f"User-agent: *\nAllow: /\nDisallow: /demo/\nDisallow: /e\nSitemap: {SITE_URL}/sitemap.xml\n"
    return body, 200, {"Content-Type": "text/plain; charset=utf-8", "Cache-Control": "public, max-age=86400"}


@app.route("/sitemap.xml")
def sitemap_xml():
    urls = "".join(f"<url><loc>{SITE_URL}{path}</loc></url>" for path in ("/", "/invest"))
    body = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>'
    return body, 200, {"Content-Type": "application/xml; charset=utf-8", "Cache-Control": "public, max-age=86400"}


ANALYTICS_EVENTS = {"view", "whatsapp", "call", "invest_calc", "compare", "viewing_builder"}
ANALYTICS_KEY = re.compile(r"^[a-z0-9_-]{0,24}$")


@app.route("/e", methods=["POST"])
def track_event():
    """Cookie-free CTA counter. Logs the event name, a short key, the page path
    and the referrer's host only: no IP address, user agent or identifier is kept."""
    payload = request.get_json(silent=True, force=True) or {}
    event = str(payload.get("e", ""))[:24]
    key = str(payload.get("k", ""))[:24]
    path = str(payload.get("p", "/"))[:80]
    ref = urllib.parse.urlsplit(str(payload.get("r", ""))[:200]).hostname or ""
    if event in ANALYTICS_EVENTS and ANALYTICS_KEY.fullmatch(key) and path.startswith("/"):
        log_cta(event, key, path, ref[:80])
    return "", 204


# Retired pages (templates removed in "strip to three pages"). Old links from
# posts, listings and QR codes land on the matching homepage chapter instead of a 500.
RETIRED_ROUTES = {
    "/experiences": "/#walk",
    "/stays": "/#viewings",
    "/harvest": "/#land",
    "/wholesale": "/#land",
    "/vitals": "/#land",
}


def _retired_redirect():
    return redirect(RETIRED_ROUTES[request.path.rstrip("/") or "/"], code=301)


for _retired_path in RETIRED_ROUTES:
    app.add_url_rule(
        _retired_path,
        endpoint=f"retired{_retired_path.replace('/', '_')}",
        view_func=_retired_redirect,
        methods=["GET", "POST"],
        strict_slashes=False,
    )


@app.route("/demo/<villa_slug>", methods=["GET", "POST"])
def custom_demo(villa_slug):
    villa = VILLA_PROSPECTS.get(villa_slug.lower())
    if villa is None:
        abort(404)

    form_data = {
        "guest_name": "",
        "checkin": "",
        "checkout": "",
        "guests": "2 Adults",
        "upsell": villa["upsells"][0],
    }
    if request.method == "GET":
        return render_template(
            "villa_funnel.html",
            villa=villa,
            form_data=form_data,
            today=date.today().isoformat(),
        )

    form_data.update({
        key: request.form.get(key, "").strip()
        for key in ("guest_name", "checkin", "checkout", "guests", "upsell")
    })
    checkin = parse_booking_date(form_data["checkin"])
    checkout = parse_booking_date(form_data["checkout"])
    errors = []

    if (
        not form_data["guest_name"]
        or len(form_data["guest_name"]) > 100
        or any(ord(character) < 32 for character in form_data["guest_name"])
    ):
        errors.append("Enter your name (up to 100 characters).")
    if checkin is None or checkin < date.today():
        errors.append("Choose a valid check-in date that is not in the past.")
    if checkout is None or (checkin and checkout <= checkin):
        errors.append("Check-out must be after check-in.")
    if form_data["guests"] not in GUEST_OPTIONS:
        errors.append("Select a valid guest count.")
    if form_data["upsell"] not in villa["upsells"]:
        errors.append("Select a valid concierge preference.")
    if errors:
        return render_template(
            "villa_funnel.html",
            villa=villa,
            form_data=form_data,
            today=date.today().isoformat(),
            error=" ".join(errors),
        ), 400

    message = (
        f"Hello {villa['name']}! I'd like to request a direct booking:\n\n"
        f"Name: {form_data['guest_name']}\n"
        f"Dates: {checkin.isoformat()} to {checkout.isoformat()}\n"
        f"Guests: {form_data['guests']}\n"
        f"Preference: {form_data['upsell']}\n\n"
        "Are these dates available for direct reservation?"
    )
    whatsapp_url = f"https://wa.me/{villa['whatsapp']}?text={urllib.parse.quote(message)}"
    return render_template(
        "villa_funnel.html",
        villa=villa,
        whatsapp_url=whatsapp_url,
        guest_name=form_data["guest_name"],
    )


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "").lower() == "true")

@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404



@app.route('/enquire', methods=['POST'])
def enquire():
    f = {k: (request.form.get(k) or '').strip() for k in ('name','phone','email','size','from')}
    if not f['name'] or not f['phone'] or not f['email']:
        return redirect(url_for('livity', error=1) + '#enquiry')
    try:
        payload = json.dumps({**f, '_subject': 'Parcel sheet - ' + f['name']}).encode()
        req = urllib.request.Request(os.environ.get('FORM_ENDPOINT', 'https://formspree.io/f/mljbrlzr'), data=payload, headers={'Content-Type': 'application/json', 'Accept': 'application/json'})
        urllib.request.urlopen(req, timeout=12)
    except Exception:
        return redirect(url_for('livity', error=1) + '#enquiry')
    return redirect(url_for('livity', sent=1) + '#enquiry')
