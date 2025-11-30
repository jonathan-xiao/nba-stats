Deployment notes
----------------

Quick start (Render, Heroku, Railway-like platforms):

- Ensure `requirements.txt` and `Procfile` are in the repo root.
- Build & start command (platforms usually autodetect Python):
  - Start command: `gunicorn -w 4 -b 0.0.0.0:$PORT app:app`

Docker (build and run locally or push to a registry):

```bash
docker build -t nba-schedule .
docker run -d -p 80:5000 --env PORT=5000 nba-schedule
```

Environment recommendations:
- `PORT` — provided by host; default 5000 when running locally.
- `FLASK_DEBUG` — set to `1` or `true` for debug mode during development only.
- `SCHEDULE_TTL` — number of seconds to cache scoreboard results (default 15). Increase to reduce external API calls.

Notes:
- The app uses `gunicorn` as WSGI server in production.
- For multiple clients or heavy traffic, consider adding a Redis-backed cache and rate-limiting so the external `nba_api` isn't overloaded.
