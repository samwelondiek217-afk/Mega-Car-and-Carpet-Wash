# FreshFold Car & Carpet Care

A small Python website for car and carpet wash bookings. It includes a booking
form, SQLite storage, service pricing, and an on-screen confirmation that
explains the next step.

## Run locally

Requires Python 3. Run:

```sh
python3 app.py
```

Then open `http://localhost:8000`. Set the `PORT` environment variable to use a
different port.

Bookings are saved to `bookings.db` beside the app. To make the site available
on the public internet, deploy it to a host that runs Python and provides a
persistent disk for the SQLite database.

## Pricing and hours

- Vacuum car wash: KSh 550
- Ordinary car wash: KSh 350
- Carpet wash: KSh 1,200 per kg for each kilogram above 20 kg; contact us for
  orders of 20 kg or less.
- Booking times: daily, 6:00 AM–9:00 PM.
