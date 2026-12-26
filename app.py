from contextlib import closing
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import sqlite3
from urllib.parse import parse_qs
import uuid


HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "8000"))
DATABASE = Path(__file__).with_name("bookings.db")
CAR_PRICES = {"vacuum": 550, "ordinary": 350}
CARPET_RATE = 1200


PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#123c35">
  <title>FreshFold | Car & Carpet Care</title>
  <style>
    :root {
      color-scheme: light;
      --ink: #18332e;
      --muted: #687b75;
      --green: #176b54;
      --green-dark: #123c35;
      --lime: #d8f27b;
      --paper: #f6f7f1;
      --line: #dfe7df;
      --white: #fff;
    }
    * { box-sizing: border-box; }
    [hidden] { display: none !important; }
    body {
      margin: 0;
      color: var(--ink);
      background: var(--paper);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont,
        "Segoe UI", sans-serif;
      line-height: 1.55;
    }
    a { color: inherit; }
    .topbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      max-width: 1160px;
      margin: auto;
      padding: 22px 28px;
    }
    .brand { font-size: 1.15rem; font-weight: 850; letter-spacing: -.04em; }
    .brand-mark { color: var(--green); }
    .hours-pill {
      padding: 8px 13px;
      border: 1px solid var(--line);
      border-radius: 999px;
      color: var(--muted);
      background: var(--white);
      font-size: .83rem;
      font-weight: 650;
    }
    .hero {
      position: relative;
      overflow: hidden;
      color: var(--white);
      background: var(--green-dark);
    }
    .hero::after {
      position: absolute;
      top: -190px;
      right: -70px;
      width: 510px;
      height: 510px;
      border: 1px solid rgba(216, 242, 123, .25);
      border-radius: 50%;
      box-shadow: 0 0 0 55px rgba(216, 242, 123, .04),
        0 0 0 110px rgba(216, 242, 123, .04);
      content: "";
      pointer-events: none;
    }
    .hero-inner {
      position: relative;
      z-index: 1;
      max-width: 1160px;
      margin: auto;
      padding: 70px 28px 78px;
    }
    .eyebrow {
      color: var(--lime);
      font-size: .76rem;
      font-weight: 800;
      letter-spacing: .16em;
      text-transform: uppercase;
    }
    h1 {
      max-width: 700px;
      margin: 18px 0;
      font-size: clamp(2.7rem, 7vw, 5.7rem);
      line-height: .99;
      letter-spacing: -.07em;
    }
    .hero p { max-width: 510px; color: #d1ded7; font-size: 1.08rem; }
    .button {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: 48px;
      padding: 12px 20px;
      border: 0;
      border-radius: 8px;
      color: var(--green-dark);
      background: var(--lime);
      font: inherit;
      font-weight: 800;
      text-decoration: none;
      cursor: pointer;
    }
    .button:disabled { opacity: .55; cursor: not-allowed; }
    main { max-width: 1160px; margin: auto; padding: 54px 28px 76px; }
    .section-heading { margin-bottom: 22px; }
    .section-heading h2 { margin: 0; font-size: clamp(1.8rem, 4vw, 2.5rem); letter-spacing: -.05em; }
    .section-heading p { margin: 7px 0 0; color: var(--muted); }
    .prices {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 16px;
      margin-bottom: 66px;
    }
    .price-card {
      min-height: 178px;
      padding: 22px;
      border: 1px solid var(--line);
      border-radius: 14px;
      background: var(--white);
    }
    .price-card .tag { color: var(--green); font-size: .77rem; font-weight: 800; text-transform: uppercase; }
    .price-card h3 { margin: 11px 0 2px; font-size: 1.12rem; }
    .price { margin: 0; font-size: 1.65rem; font-weight: 850; letter-spacing: -.04em; }
    .price-unit { font-size: .9rem; font-weight: 650; letter-spacing: 0; }
    .price-note { margin: 7px 0 0; color: var(--muted); font-size: .87rem; }
    .booking-layout { display: grid; grid-template-columns: .9fr 1.1fr; gap: 60px; align-items: start; }
    .booking-copy { position: sticky; top: 24px; }
    .booking-copy h2 { margin: 0 0 12px; font-size: clamp(2rem, 4vw, 3.2rem); line-height: 1.05; letter-spacing: -.06em; }
    .booking-copy > p { color: var(--muted); }
    .step-list { display: grid; gap: 14px; margin-top: 28px; }
    .step { display: flex; gap: 12px; align-items: flex-start; color: var(--muted); font-size: .92rem; }
    .step-number {
      display: grid;
      flex: 0 0 27px;
      height: 27px;
      place-items: center;
      border-radius: 50%;
      color: var(--green-dark);
      background: var(--lime);
      font-size: .8rem;
      font-weight: 850;
    }
    form {
      display: grid;
      gap: 17px;
      padding: 27px;
      border: 1px solid var(--line);
      border-radius: 16px;
      background: var(--white);
      box-shadow: 0 12px 36px rgba(24, 51, 46, .05);
    }
    .form-title { margin: 0 0 2px; font-size: 1.25rem; }
    .field { display: grid; gap: 6px; }
    label { font-size: .87rem; font-weight: 750; }
    input, select {
      width: 100%;
      min-height: 46px;
      padding: 10px 12px;
      border: 1px solid #cbd8cf;
      border-radius: 7px;
      color: var(--ink);
      background: var(--white);
      font: inherit;
    }
    input:focus, select:focus { outline: 3px solid rgba(23, 107, 84, .16); border-color: var(--green); }
    .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 13px; }
    .help { margin: 0; color: var(--muted); font-size: .81rem; }
    .notice { display: none; padding: 11px 13px; border-radius: 7px; font-size: .88rem; }
    .notice.show { display: block; }
    .notice.info { color: #285544; background: #edf7e6; }
    .notice.error { color: #842f27; background: #fff0ed; }
    .success {
      margin: 0 0 28px;
      padding: 16px 18px;
      border: 1px solid #b9dba8;
      border-radius: 10px;
      color: #244b35;
      background: #eff8e8;
    }
    .success strong { display: block; margin-bottom: 3px; }
    footer { padding: 22px 28px; color: #d1ded7; background: var(--green-dark); text-align: center; font-size: .85rem; }
    @media (max-width: 760px) {
      .topbar { padding: 17px 18px; }
      .hero-inner { padding: 54px 20px 62px; }
      main { padding: 42px 18px 60px; }
      .prices { grid-template-columns: 1fr; gap: 11px; margin-bottom: 48px; }
      .price-card { min-height: auto; }
      .booking-layout { grid-template-columns: 1fr; gap: 25px; }
      .booking-copy { position: static; }
      form { padding: 20px; }
      footer { padding: 20px 18px; }
    }
    @media (max-width: 420px) {
      .hours-pill { font-size: .72rem; }
      .form-row { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <header class="topbar">
    <a class="brand" href="#" aria-label="FreshFold home">fresh<span class="brand-mark">fold</span>.</a>
    <span class="hours-pill">Open daily · 6:00 AM – 9:00 PM</span>
  </header>
  <section class="hero">
    <div class="hero-inner">
      <div class="eyebrow">Car & carpet care</div>
      <h1>A cleaner feel.<br>A fresher day.</h1>
      <p>Thoughtful care for your car and carpets. Choose a service and request a time that works for you.</p>
      <a class="button" href="#book">Book a service</a>
    </div>
  </section>
  <main>
    <section aria-labelledby="services-title">
      <div class="section-heading">
        <h2 id="services-title">Simple, clear pricing</h2>
        <p>Know what to expect before you book.</p>
      </div>
      <div class="prices">
        <article class="price-card">
          <div class="tag">Car wash</div>
          <h3>Vacuum wash</h3>
          <p class="price">KSh 550</p>
          <p class="price-note">A thorough clean with interior vacuuming.</p>
        </article>
        <article class="price-card">
          <div class="tag">Car wash</div>
          <h3>Ordinary wash</h3>
          <p class="price">KSh 350</p>
          <p class="price-note">A dependable everyday exterior wash.</p>
        </article>
        <article class="price-card">
          <div class="tag">Carpet wash</div>
          <h3>Over 20 kg</h3>
          <p class="price">KSh 1,200 <span class="price-unit">/ kg above 20 kg</span></p>
          <p class="price-note">Only kilograms above 20 kg are charged. Please contact us for 20 kg or less.</p>
        </article>
      </div>
    </section>
    <section class="booking-layout" id="book" aria-labelledby="booking-title">
      <div class="booking-copy">
        <div class="eyebrow" style="color: var(--green)">Book online</div>
        <h2 id="booking-title">Your next clean starts here.</h2>
        <p>Send a booking request in under a minute. We’ll show your request reference and the next step as soon as it’s submitted.</p>
        <div class="step-list">
          <div class="step"><span class="step-number">1</span><span>Choose your service and a preferred date and time.</span></div>
          <div class="step"><span class="step-number">2</span><span>Submit your request to receive an on-screen confirmation.</span></div>
          <div class="step"><span class="step-number">3</span><span>We’ll contact you using the phone number provided to confirm availability.</span></div>
        </div>
      </div>
      <div>
        {{success}}
        <form method="post" action="/book" id="booking-form">
          <h3 class="form-title">Request a booking</h3>
          <div class="field">
            <label for="name">Your name</label>
            <input id="name" name="name" autocomplete="name" maxlength="100" required>
          </div>
          <div class="field">
            <label for="phone">Phone number</label>
            <input id="phone" name="phone" type="tel" autocomplete="tel" maxlength="30"
              placeholder="+254 700 000 000" required>
            <p class="help">We’ll use this to confirm your booking.</p>
          </div>
          <div class="field">
            <label for="service">Service</label>
            <select id="service" name="service" required>
              <option value="">Choose a service</option>
              <option value="vacuum">Car — Vacuum wash (KSh 550)</option>
              <option value="ordinary">Car — Ordinary wash (KSh 350)</option>
              <option value="carpet">Carpet wash (KSh 1,200/kg above 20 kg)</option>
            </select>
          </div>
          <div class="field" id="weight-field" hidden>
            <label for="weight">Carpet weight (kg)</label>
            <input id="weight" name="weight" type="number" min="20.01" step="0.01" inputmode="decimal">
            <p class="help">KSh 1,200 per kg applies only to weight above 20 kg. For 20 kg or less, please contact us.</p>
            <p class="help" id="carpet-price-preview" aria-live="polite"></p>
          </div>
          <div class="form-row">
            <div class="field">
              <label for="booking-date">Preferred date</label>
              <input id="booking-date" name="booking_date" type="date" required>
            </div>
            <div class="field">
              <label for="booking-time">Preferred time</label>
              <input id="booking-time" name="booking_time" type="time" min="06:00" max="21:00" required>
            </div>
          </div>
          <p class="help">Bookings are accepted daily from 6:00 AM to 9:00 PM.</p>
          <div class="notice info" id="carpet-notice" role="status"></div>
          <button class="button" id="submit-button" type="submit">Send booking request</button>
        </form>
      </div>
    </section>
  </main>
  <footer>FreshFold Car & Carpet Care · Open daily, 6:00 AM – 9:00 PM</footer>
  <script>
    const form = document.getElementById("booking-form");
    const service = document.getElementById("service");
    const weightField = document.getElementById("weight-field");
    const weight = document.getElementById("weight");
    const carpetPricePreview = document.getElementById("carpet-price-preview");
    const notice = document.getElementById("carpet-notice");
    const submitButton = document.getElementById("submit-button");
    const dateInput = document.getElementById("booking-date");
    const localToday = new Date();
    dateInput.min = new Date(localToday.getTime() - localToday.getTimezoneOffset() * 60000)
      .toISOString().slice(0, 10);

    function updateServiceFields() {
      const isCarpet = service.value === "carpet";
      weightField.hidden = !isCarpet;
      weight.required = isCarpet;
      notice.classList.remove("show");
      carpetPricePreview.textContent = "";
      submitButton.disabled = false;
      if (isCarpet && weight.value && Number(weight.value) <= 20) {
        notice.textContent = "For carpet orders of 20 kg or less, please contact us to arrange pricing.";
        notice.classList.add("show");
        submitButton.disabled = true;
      } else if (isCarpet && weight.value && Number.isFinite(Number(weight.value))) {
        const estimate = Math.round((Number(weight.value) - 20) * 1200);
        carpetPricePreview.textContent = `Estimated price: KSh ${estimate.toLocaleString("en-KE")}`;
      }
    }
    service.addEventListener("change", updateServiceFields);
    weight.addEventListener("input", updateServiceFields);

    form.addEventListener("submit", function (event) {
      const selectedTime = document.getElementById("booking-time").value;
      if (selectedTime && (selectedTime < "06:00" || selectedTime > "21:00")) {
        event.preventDefault();
        notice.textContent = "Please choose a time between 6:00 AM and 9:00 PM.";
        notice.className = "notice error show";
      }
    });

    {{confirmation}}
  </script>
</body>
</html>
"""


def initialize_database():
    with closing(sqlite3.connect(DATABASE)) as connection:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS bookings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reference TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    service TEXT NOT NULL,
                    weight_kg TEXT,
                    booking_date TEXT NOT NULL,
                    booking_time TEXT NOT NULL,
                    price_ksh INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL
                )
                """
            )


def render_page(success="", confirmation=""):
    return PAGE.replace("{{success}}", success).replace(
        "{{confirmation}}", confirmation
    )


def escaped_confirmation(reference, service_name, price, weight):
    detail = f"{service_name}"
    if weight is not None:
        detail += f" — {weight} kg"
    message = (
        f"Booking request received! Reference: {reference}. "
        f"{detail}, KSh {price:,}. Next step: we’ll contact you at the phone "
        "number you provided to confirm availability."
    )
    payload = json.dumps(message).replace("<", "\\u003c").replace(">", "\\u003e")
    return f"window.alert({payload});"


class BookingHandler(BaseHTTPRequestHandler):
    def send_html(self, body, status=200):
        encoded = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self):
        if self.path != "/":
            self.send_error(404, "Page not found")
            return
        self.send_html(render_page())

    def do_POST(self):
        if self.path != "/book":
            self.send_error(404, "Page not found")
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_error(400, "Invalid request")
            return
        if length <= 0 or length > 16_384:
            self.send_error(400, "Invalid request size")
            return

        fields = parse_qs(
            self.rfile.read(length).decode("utf-8", errors="replace"),
            keep_blank_values=True,
        )
        value = lambda key: fields.get(key, [""])[0].strip()
        name = value("name")
        phone = value("phone")
        service = value("service")
        booking_date = value("booking_date")
        booking_time = value("booking_time")
        weight_text = value("weight")
        error = None
        weight = None

        if not name or len(name) > 100:
            error = "Please enter your name (up to 100 characters)."
        elif (
            len(phone) > 30
            or len(re.sub(r"[\s()+.-]", "", phone)) < 7
            or not re.fullmatch(r"[0-9\s()+.-]+", phone)
        ):
            error = "Please enter a valid phone number."
        elif service not in (*CAR_PRICES.keys(), "carpet"):
            error = "Please choose one of the listed services."
        elif service == "carpet":
            try:
                weight = Decimal(weight_text)
            except (InvalidOperation, ValueError):
                error = "Please enter the carpet weight in kilograms."
            if error is None and (
                not weight.is_finite()
                or weight <= 20
                or weight.as_tuple().exponent < -2
            ):
                error = "Carpet booking requests through this form require a weight over 20 kg. Please contact us for 20 kg or less."
                if weight.is_finite() and weight > 20 and weight.as_tuple().exponent < -2:
                    error = "Please enter carpet weight to no more than two decimal places."
        try:
            requested_date = date.fromisoformat(booking_date)
            requested_time = time.fromisoformat(booking_time)
            requested_datetime = datetime.combine(requested_date, requested_time)
            if error is None and requested_datetime < datetime.now():
                error = "Please choose a date and time that has not passed."
            if error is None and not (time(6, 0) <= requested_time <= time(21, 0)):
                error = "Please choose a time between 6:00 AM and 9:00 PM."
        except ValueError:
            if error is None:
                error = "Please choose a valid booking date and time."

        if error:
            page = render_page(
                f'<p class="success" role="alert"><strong>Booking not submitted</strong>{escape(error)}</p>'
            )
            self.send_html(page, status=400)
            return

        price = (
            CAR_PRICES[service]
            if service in CAR_PRICES
            else int((weight - Decimal("20")) * CARPET_RATE)
        )
        service_name = {
            "vacuum": "Car — Vacuum wash",
            "ordinary": "Car — Ordinary wash",
            "carpet": "Carpet wash",
        }[service]
        reference = uuid.uuid4().hex[:8].upper()
        with closing(sqlite3.connect(DATABASE)) as connection:
            with connection:
                connection.execute(
                    """
                    INSERT INTO bookings
                        (reference, name, phone, service, weight_kg, booking_date,
                         booking_time, price_ksh, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        reference,
                        name,
                        phone,
                        service,
                        str(weight) if weight is not None else None,
                        booking_date,
                        booking_time,
                        price,
                        datetime.now().isoformat(timespec="seconds"),
                    ),
                )

        summary = (
            f'<p class="success" role="status"><strong>Request received · '
            f'{escape(reference)}</strong>{escape(service_name)}'
            f'{" · " + escape(str(weight)) + " kg" if weight is not None else ""}'
            f' · KSh {price:,}. We’ll call you to confirm availability.</p>'
        )
        confirmation = escaped_confirmation(
            reference,
            service_name,
            price,
            str(weight) if weight is not None else None,
        )
        self.send_html(render_page(summary, confirmation))

    def log_message(self, format_string, *args):
        print(f"{self.address_string()} - {format_string % args}")


if __name__ == "__main__":
    initialize_database()
    print(f"FreshFold booking site listening on port {PORT}")
    print("Public Internet access requires deployment to a hosting provider.")
    ThreadingHTTPServer((HOST, PORT), BookingHandler).serve_forever()
    
