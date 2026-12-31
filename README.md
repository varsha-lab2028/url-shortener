# URL Shortener API

## Problem
Build a backend URL-shortener service that accepts a long URL and generates a shortened version for it. 
Users should be able to easily access the shortened URL to be redirected to the original URL and see the number of times the shortened URL was used. 

## Users
The primary users are people or applications who want to convert long URLs to into shorter ones so that is easier to share them. 
The API may also be used developers or services that want to programmatically create and track shortened URLs.
Short links fit in character-limited places (SMS, bios, printed material), and click counts tell the sharer whether a link is being used.

## Assumptions
- The service runs as a single backend instance.
- SQLite is sufficient for storage for this exercise.
- Authentication is not required.
- Short codes must be unique.
- Only valid HTTP/HTTPS URLs will be accepted.
- A shortened URL remains available indefinitely.
- Click counts are incremented whenever a valid short URL is accessed.
- Advanced features such as custom aliases, expiration dates, rate limiting, and user accounts are outside the scope of this version.

## Definition of Done
The project is complete when:
### Behaviour:
- `POST /shorten` with a valid URL returns `201` and a short code.
- `POST /shorten` with an invalid URL (not http/https, or no host) returns `422`.
- `POST /shorten` with a URL already stored returns `200` and the same code; no new row is created.
- `GET /{code}` for a known code returns `302` with `location` set to the original URL, and increments `clicks` by 1.
- `GET /{code}` with an unknown code returns `404`.
- `GET /stats/{code}` returns `200` and the click count.
- `GET /stats/{code}` with an unknown code returns `404`.
- After N visits to `GET /{code}`, the stats show N clicks.
- Data survives a server restart (stored in SQLite).

### Tests:
- Tests cover each endpoint's happy path, plus invalid URL, unknown code, and duplicate URL.
- Each test runs against a fresh database.
- `pytest -v` passes with no failures.

### Delivery:
- `uvicorn app.main:app --reload` starts the server from a fresh clone.
- The README explains how to install, run, and test.
- The README lists design decisions, rejected alternatives, and known limitations.

## Design 
### Stack
- FastAPI + SQLite.
- Why: FastAPI validates input and generates `/docs` with little boilerplate; SQLite is a single file with no server to set up.

### Data model
One table, `urls`:

| Column | Type | Notes |
|---|---|---|
| `code` | TEXT | Primary key |
| `original_url` | TEXT | NOT NULL, UNIQUE, stored normalized |
| `clicks` | INTEGER | NOT NULL, default 0 |
| `created_at` | TEXT | Default current timestamp |

### Short codes
- 7 random base62 characters, generated with Python's `secrets` module.
- Collisions: `code` is the primary key; on an insert error, generate a new code and retry (max 5 attempts).
- Why: codes can't be guessed in sequence, and 62^7 ≈ 3.5 trillion makes collisions rare.

### Redirect status
- HTTP 302 is used for temporary redirection.
- The `Cache-Control: no-store` header instructs caches not to store the redirect response, helping ensure subsequent visits reach the server for click counting.

### Duplicate URLs
- Return the existing code with `200`; a new URL returns `201`.
- Normalization: trim whitespace, lowercase scheme and host; path left as-is.
- Race: `UNIQUE` on `original_url`; on a violation, fetch and return the existing row.
- Why: one URL maps to one code, so stats aren't split across duplicates.

### Validation
- `http` or `https` scheme with a host. Anything else returns `422`.

### Click counting
- Code: `UPDATE urls SET clicks = clicks + 1 WHERE code = ?`.
