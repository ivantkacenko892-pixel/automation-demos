# webhook-telegram-relay

A small HTTP service that receives **signed webhooks** (from CI, forms, monitoring, e-shops, anything that can send JSON)
and forwards them to Telegram as nicely formatted messages.

> Portfolio demo project. Pure Python standard library (`http.server`, `hmac`, `urllib`), no third-party dependencies.

## Demo

Offline: `examples/demo.py` starts the relay on a free local port, sends one correctly signed webhook and one forged one:

```bash
python examples/demo.py
```

```text
1) a correctly signed webhook
  [Telegram would receive, parse_mode=HTML]
    <b>Deploy finished</b>
    main -&gt; production &amp; checks &lt;ok&gt;
  HTTP 200 {'status': 'sent'}

2) the same webhook with a forged signature
  HTTP 401 {'error': 'invalid signature'}
```

Note how the payload text `main -> production & checks <ok>` is escaped before it reaches Telegram.

## Features

- `POST /webhook` accepts a JSON object and sends a message built from your template
- **HMAC-SHA256 signature** check (`X-Signature: sha256=...`) with constant-time comparison - unsigned or forged requests get `401`
- Message templates with `{{ placeholders }}`, dotted paths (`user.name`, `items.0.title`); **values are HTML-escaped**, so a payload cannot inject markup
- Request size limit (`413`), strict validation (`400`/`411`/`422`), no internal error details leaked (`502`)
- `GET /healthz` for load balancers and uptime checks
- Listens on `127.0.0.1` by default; **dry run by default** (messages are printed, nothing is sent until `--send`)

## Quick start

```bash
export WEBHOOK_SECRET="change-me"
python -m relay --port 8080                       # dry run
```

Send a signed test request:

```bash
BODY='{"title":"Deploy finished","message":"main -> production"}'
SIG="sha256=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$WEBHOOK_SECRET" | sed 's/^.* //')"
curl -X POST http://127.0.0.1:8080/webhook -H "X-Signature: $SIG" -H "Content-Type: application/json" -d "$BODY"
```

The same in Python:

```python
import hashlib, hmac, json, urllib.request

secret, body = b"change-me", json.dumps({"title": "Hello", "message": "from Python"}).encode()
signature = "sha256=" + hmac.new(secret, body, hashlib.sha256).hexdigest()
request = urllib.request.Request("http://127.0.0.1:8080/webhook", data=body, headers={"X-Signature": signature}, method="POST")
print(urllib.request.urlopen(request).read())
```

Send to Telegram for real:

```bash
export TELEGRAM_BOT_TOKEN="123456:ABC..."
export TELEGRAM_CHAT_ID="@my_channel"
python -m relay --send --template '<b>{{ title }}</b>\n{{ message }}'
```

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `--host` | `127.0.0.1` | interface to listen on |
| `--port` | `8080` | port |
| `--template` | `<b>{{ title }}</b>\n{{ message }}` | message template |
| `--template-file` | none | read the template from a file |
| `--send` | off | really send to Telegram |

Environment: `WEBHOOK_SECRET` (required), `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` (for `--send`).

## Responses

| Code | When |
| --- | --- |
| 200 | message delivered |
| 400 | body is not a JSON object |
| 401 | missing or invalid signature |
| 411 / 413 | no `Content-Length` / body too large |
| 422 | the payload fills none of the template placeholders |
| 502 | Telegram delivery failed (details only in the server log) |

## How it works

| Module | Responsibility |
| --- | --- |
| `relay/signature.py` | sign and verify HMAC-SHA256 |
| `relay/template.py` | placeholder lookup and safe rendering |
| `relay/server.py` | HTTP handler with validation and error mapping |
| `relay/telegram.py` | tiny Bot API client (`urllib`) |
| `relay/cli.py` | arguments and start-up |

## Tests

```bash
python -m unittest discover -v
```

The tests start the real server on a random local port and talk to it over HTTP with a fake sender.

## Production notes and limitations

- Put it behind an HTTPS reverse proxy (nginx, Caddy); the signature protects integrity, not confidentiality.
- There is no replay protection. A common improvement is to sign a timestamp together with the body and reject old requests.
- `http.server` is fine for light webhook traffic; use a production server for heavy load.

## License

MIT
