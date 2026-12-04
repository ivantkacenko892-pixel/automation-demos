# salon-booking-bot

A Telegram bot that lets the clients of a small **salon, clinic or studio** book, check and cancel appointments in a few taps -
no phone calls, no double bookings. The owner gets a message for every booking, and clients get a reminder before their visit.
Talks English, German and Ukrainian.

> Portfolio demo project for a fictional salon ("Salon Lumen") with **synthetic data**. Pure Python standard library, no third-party dependencies.

Typical use: a hairdresser, barber, nail studio or dentist who loses time (and clients) on phone and messenger bookings.

## Try it in 30 seconds (offline, no Telegram needed)

```bash
python examples/demo.py          # three scripted scenes: booking, a race for one slot, cancellation
python -m booking                # chat with the bot in your terminal
python -m booking --lang de      # the same in German (en, de, uk)
```

The demo plays the real conversation logic, not a mock-up:

```
Anna: /start
Bot: Hello, Anna! I'm the booking assistant of Salon Lumen. You can book a visit in a few taps - no calls, no waiting.
     [Book a visit] [My bookings]
Anna taps [Book a visit]
Bot: What would you like to book?
     [Haircut · 45 min · 35 €]
     [Coloring · 120 min · 90 €]
     ...
Anna taps [Haircut · 45 min · 35 €]
Bot: Haircut: pick a day.
     [Tue 14 Jan] [Wed 15 Jan]
     ...
Anna taps [Tue 14 Jan]
Bot: Haircut, Tue 14 Jan: pick a time.
     [11:00] [13:00] [13:30]
     ...
Anna taps [11:00]
Bot: Please confirm your booking:
     Haircut - 35 €
     Tue 14 Jan, 11:00
     [Yes, book it] [No, cancel]
Anna taps [Yes, book it]
  -> salon owner is notified: New booking: Anna, Haircut, Tue 14 Jan, 11:00
Bot: Done! Haircut, Tue 14 Jan, 11:00.
  -> reminder sent to Anna: Reminder: Haircut at Salon Lumen, Tue 14 Jan, 11:00.
```

Note that 10:00 and 12:00 are missing from the list of times: other clients already booked them, and a 45-minute haircut
at 11:30 would run into the next visit. Two clients cannot take the same slot either:

```
Mia taps [Yes, book it]
Bot: Done! Haircut, Tue 14 Jan, 13:00.
Leo taps [Yes, book it]                      <- Leo's screen was out of date
Bot: Sorry, that time has just been taken.
     Haircut, Tue 14 Jan: pick a time.
     [14:00] [14:30] [15:00] ...
```

## What the bot does

- **Books** a service on a free day and time. Only times where the service *fits* are offered: before closing, not too soon
  (the lead time is configurable), and clear of other bookings.
- **Shows and cancels** the client's own bookings. Nobody can cancel somebody else's visit.
- **Notifies the owner** of every new booking and cancellation.
- **Reminds clients** before the visit (by default 24 hours), exactly once.
- **Survives restarts and bad input**: stale buttons, tampered button data and unknown messages get a friendly "let's start again".

## Run it for real

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy its token.
2. Optional: send `/start` to a bot such as @userinfobot to find your own chat id - the owner notifications go there.
3. Start it:

```bash
export TELEGRAM_BOT_TOKEN=123456:your-token     # Windows PowerShell: $env:TELEGRAM_BOT_TOKEN="..."
export OWNER_CHAT_ID=123456789                  # optional
python -m booking --live --config examples/salon.example.json --db bookings.db --lang en
```

The token is read from the environment only; it is never printed, logged or stored, and it does not appear in error messages.
Without `--live` the bot is a terminal chat, so trying things out can never message a real person.

The bot polls Telegram (no public server or webhook needed), so it runs on any always-on machine: a small VPS, a Raspberry Pi or an office PC.

## Configure your own salon

Copy [`examples/salon.example.json`](examples/salon.example.json) and edit it:

| Field | Meaning |
| --- | --- |
| `name` | shown in the greeting, the confirmation and the reminder |
| `services` | `id` (a-z, 0-9, `_`, `-`), `name`, `minutes`, `price` |
| `opening_hours` | `{"tue": ["10:00", "18:00"], ...}`; a day that is not listed is closed |
| `step_minutes` | start times are offered every N minutes (default 30) |
| `lead_minutes` | the earliest bookable time from now (default 120) |
| `days_ahead` | how far ahead clients can book (default 14) |
| `reminder_hours` | send the reminder this long before the visit (default 24) |
| `currency` | `EUR`, `USD`, `UAH`, `GBP` or any code |

A mistake in the file is reported with a clear message instead of a stack trace.

## How it works

```
Telegram  <->  telegram.py (Bot API client)  <->  bot.py (polling loop)
                                                      |
                              console.py (terminal)   |   reminders.py
                                       \              |   /
                                        flow.py  (conversation state machine)
                                           |             |
                                       slots.py       store.py (SQLite)
```

- **`flow.py`** knows nothing about Telegram: it takes an incoming message or button press and returns replies with buttons.
  That is why the same logic runs in the terminal, in the tests, in the demo video and behind the real bot.
- **`store.py`** keeps bookings in SQLite. The clash check and the insert happen in one `BEGIN IMMEDIATE` transaction, so
  two clients cannot book overlapping times even if they press the button at the same moment.
- **`slots.py`** computes the free start times: opening hours, service length, lead time, existing bookings.
- **`reminders.py`** marks a booking as reminded only *after* the message was sent: a network error means "retry next time",
  a success never repeats.
- **`bot.py`** confirms updates by advancing the offset, backs off exponentially while Telegram is unreachable, and isolates
  failures: one blocked user or one bug in one conversation is logged and skipped, the bot keeps serving everybody else.
- **Safe input handling**: only private chats are served; button data is validated against the current state and never trusted.

## Tests

```bash
python -m unittest discover -v
```

107 tests with a fake Telegram transport and temporary databases (no network): slot arithmetic, the race for one slot,
cancellation rights, reminder windows and retries, error messages that must not leak the token, translation completeness
(every language has the same texts and placeholders), the bot loop under network failures.

## Limitations

- One master / one chair. Several masters need a `master_id` column and a per-master schedule.
- Times are the salon's local wall-clock times without time zones.
- The half-finished conversation of each client lives in memory; after a restart a client simply sees "Let's start again".
- No payments, no deposits, no calendar sync, no admin panel - those are the natural next steps.

## License

MIT
