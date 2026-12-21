# URL shortener API

The application base URL is `http://localhost:8080` in the default configuration. The committed
[OpenAPI 3 artifact](openapi.yaml) describes the implemented routes.

## Create

`POST /api/v1/urls`

```json
{
  "originalUrl": "https://example.com/path",
  "customAlias": "example",
  "expiresAt": null
}
```

`originalUrl` is required, at most 2048 characters, and must be an absolute HTTP(S) URL.
`customAlias` is optional and, when supplied, is trimmed and must match `[A-Za-z0-9_-]{3,64}` and be unused.
`expiresAt` is optional and, when supplied, must be a future instant. The successful response is
201 with `ShortUrlResponse`.

Optional header `Idempotency-Key`: equivalent reuse returns the existing URL (also 201 in this
implementation); reuse with a different original URL, expiration, or custom-alias request is 409.

Typical statuses: 201 created, 400 invalid request/URL/expiration, 409 alias or idempotency
conflict, 429 create rate limit exceeded.

## Details

`GET /api/v1/urls/{code}` returns 200 `ShortUrlResponse` for an active, unexpired URL.

## Redirect

`GET /{code}` returns the configured redirect status with `Location: <originalUrl>` for an active URL.
The default status is 302; `app.redirect-status` supports 301, 302, 307, or 308. Optional
`Referer`, `User-Agent`, and `X-Correlation-ID` headers are accepted and analytics may record
truncated values. It returns 404 for unknown codes and 410 for inactive or expired codes.

## Deactivate

`DELETE /api/v1/urls/{code}` performs a soft deactivation and returns 204. Unknown codes return
404; inactive or expired codes return 410.

## Analytics

`GET /api/v1/urls/{code}/analytics` returns:

- `totalClicks`
- `clicksByDate`
- `referrerDistribution`
- `userAgentDistribution`
- `countryCodeBreakdown` (currently always empty)

The implementation returns 404 or 410 for missing/inactive URLs in the same way as details.

## Error shape

The application's exception advice emits:

```json
{"error":"..."}
```

The create rate-limit filter instead emits `{"error":"rate_limit_exceeded"}` with 429. The limit
is process-local: 10 POST requests to `/api/v1/urls` per remote address per 60 seconds.
