# trendscout

Free, personal-use trend scanner. It costs **$0** to run. No paid services, no paid X API, no scraping of `x.com`/`twitter.com`, no private X endpoints, no headless browser on X, no Nitter/twikit. Only free public official APIs plus your own manually exported X analytics CSV.

## What works

- `scan`: fetch enabled sources, print top 15 trends with source, score, link; skipped sources printed.
- `ideas`: 5 post ideas in angles: hot take, thread, question, how-to, story; template-based by default; optional LLM flag.
- `mystats`: from imported X CSV, show best posts by impressions and engagement rate, best posting hours UTC, best topics, best formats.
- `report`: write `reports/YYYY-MM-DD-topic.md`.
- `watch`: re-scan interval; print only new or rapidly rising.
- `import-x`: import manually exported X analytics CSV.
- `see-me`: live digest; classify topics; append exciting items to `see-me.md`.

## Sources

| Source | Key | Notes |
|---|---|---|
| Hacker News | no key | Official Algolia API `https://hn.algolia.com/api/v1`; works with zero setup. |
| Reddit | free OAuth script app | Official API only; skips if keys missing. |
| Bluesky | free account + app password | Official AT Protocol `com.atproto.server.createSession` + `app.bsky.feed.searchPosts`; skips if credentials missing. |
| Google Trends | no key | `pytrends`; unofficial; optional extra; wrapped; backs off on 429; skips on failure. |
| Wikipedia | no key | Official Wikipedia REST search + Wikimedia Pageviews API; spiking articles. |
| Your X analytics | manual CSV | `import-x`; no paid X API; no scraping. |

## Install

Python 3.11+.

```bash
cd trendscout
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
```

Optional Google Trends:

```bash
.venv/bin/python -m pip install -e ".[dev,google-trends]"
```

Optional no paid LLM enhancement uses an OpenAI-compatible endpoint; default needs no LLM.

## Secrets

```bash
cp .env.example .env
```

Never commit `.env`. Keys are read from environment or local `.env` inside `trendscout`. Nothing secret is printed or cached.

### Reddit optional free keys

1. Create a free account.
2. Create a script app at `https://www.reddit.com/prefs/apps`.
3. Redirect URI can be `http://localhost:8080`; it is not used by this read-only tool.
4. Set:

```bash
REDDIT_CLIENT_ID=
REDDIT_CLIENT_SECRET=
REDDIT_USERNAME=
REDDIT_PASSWORD=
REDDIT_USER_AGENT=trendscout/0.1 (personal use)
```

### Bluesky optional free keys

1. Create a free Bluesky account.
2. Create an app password at `https://bsky.app/settings/app-passwords`; do not use your main password.
3. Set:

```bash
BSKY_IDENTIFIER=you.bsky.social
BSKY_APP_PASSWORD=
BSKY_SERVICE=https://bsky.social
```

### Optional LLM

No LLM is needed. With `trendscout ideas "topic" --llm`, use a free tier or local model:

```bash
TRENDSCOUT_LLM_BASE_URL=http://localhost:11434/v1
TRENDSCOUT_LLM_MODEL=llama3.1
TRENDSCOUT_LLM_API_KEY=
```

and set `llm.enabled: true` in `config.yaml`, or rely on `--llm`. Falls back to templates on error.

## Commands

```bash
# installed script
.venv/bin/trendscout scan "AI"
.venv/bin/trendscout scan "AI" --limit 15
.venv/bin/trendscout ideas "AI"
.venv/bin/trendscout ideas "AI" --llm
.venv/bin/trendscout import-x path/to/export.csv
.venv/bin/trendscout mystats
.venv/bin/trendscout report "AI"
.venv/bin/trendscout report "AI" --llm
.venv/bin/trendscout watch "AI" --every 60
.venv/bin/trendscout see-me "tech" --limit 15 --save see-me.md

# or from repo root without installing script
PYTHONPATH=. python3 -m trendscout scan "AI"
```

Optional `--config path/to/config.yaml`.

## X analytics CSV

Export CSV manually from X analytics. No connected app needed. Column names vary; parser is flexible.

Recognized aliases include:

- date/time: `date`, `time`, `timestamp`, `created_at`, `posted at`, `post date`
- text: `text`, `tweet`, `content`, `post`, `body`, `full text`
- impressions: `impressions`, `views`, `view count`, `tweet impressions`
- engagements: `engagements`, `total engagements`, `interactions`
- likes: `likes`, `favorites`, `like count`
- replies: `replies`, `reply count`
- reposts: `reposts`, `retweets`, `retweet count`, `shares`
- topic: `topic`, `topics`, `tags`, `hashtags`, `category`
- format: `format`, `type`, `post type`, `tweet type`

Simple manual CSV also works:

```csv
date,text,impressions,likes,replies,reposts
2024-01-01,hello world,100,5,2,1
```

`engagements` falls back to likes+replies+reposts. Engagement rate = engagements / impressions. Hour grouping uses UTC when timestamps include timezone; otherwise parsed as UTC. `reports/` and `data.db*` are gitignored.

## Config

`config.yaml`: `cache_ttl_seconds`, `topics` with `name`, `subreddits`, `weight`, `sources.*.enabled`, `sources.*.weight`, `scoring`, `hn`, `reddit`, `bluesky`, `wikipedia`, `google_trends`, `llm`. See comments in `SETUP_TODO.md`.

## Scoring

- Normalize raw scores 0-1 within each source.
- Trend = weighted blend: `velocity` 0.45 + `recency` 0.30 + `cross_source` 0.25.
- Velocity = score growth per hour using stored SQLite history; no history falls back to normalized source score; negative growth clamped.
- Recency decays over 48h; half-life dampening.
- Cross-source keyword-overlap clustering; 2+ sources boost.
- Source weights multiply final score.
- Cache in `data.db`, default TTL 900s.

## Tests

```bash
.venv/bin/python -m pytest
```

Unit tests for scoring, clustering, CSV parsing, mystats, tui use fixtures; no network.

## optional terminal ui

plain text cli stays unchanged. launch the separate black and white tui with:
```bash
trendscout
trendscout tui
```

or without installing:
```bash
PYTHONPATH=. python3 -m trendscout tui
```

tui keys: `j/k` move, `enter` brief, `o` open, `c` copy, `r` rescan, `:` command, `?` help, `q` quit. commands: `scan`, `ideas`, `stats`, `watch`, `report`, `import-x`, `topic`, `sources`, `theme`, `history`, `export`, `quit`, `mystats`, `digest`, `see-me`, `clear`, `help`. plain text without `:` scans that topic. no slash popup. dark default, light inverted. proof screenshots in `screenshots/`. see `FEATURES.md`.

## Known limitations

- Google Trends via pytrends is unofficial; can be rate-limited; no key but no guarantee; optional.
- Reddit/Bluesky skip without free credentials.
- Wikipedia Pageviews has reporting lag; spikes are approximate.
- Cross-source matching is simple keyword overlap; not semantic.
- X stats are only as good as manual CSV; no paid API; no scraping.
- LLM enhancement is optional and not verified; templates are default.
- HN Algolia search relevance is not guaranteed.
