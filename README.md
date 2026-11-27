# trendscout

free personal trend scanner for developers and students. $0 to run. no paid apis, no scraping, no x.com/twitter.com access. only free public rss, official apis, and your manual x analytics csv.

## what works

- `scan "topic"` — fetch live trends from rss/apis, ranked with score
- `ideas "topic"` — 5 post angles: hot take, thread, question, how-to, story
- `mystats` — best posts by impressions/engagement, best hours, topics, formats from x csv
- `report "topic"` — markdown report to `reports/YYYY-MM-DD-topic.md`
- `watch "topic" --every 60` — live re-scan, new/rising items only
- `import-x path/to/export.csv` — import x analytics csv
- `digest "topic"` — category-first student/dev digest, saves to `see-me.md`
- `ask "phrase"` — natural language to category, then digest
- `sources --test` — test every feed, show http code, latency, item count
- `tui` — black/white terminal ui with category tabs, ledger, brief pane

## sources (free, public, no keys required by default)

| source | type | notes |
|---|---|---|
| medium | rss tags | `medium.com/feed/tag/{tag}`, multiple tags per category |
| substack | rss feeds | bytebytego, pragmatic engineer, sebastian raschka, etc. |
| reddit | rss subs | algorithms, leetcode, compsci, learnprogramming, etc. (no oauth needed) |
| dev.to | api | `dev.to/api/articles?tag={tag}&top=7`, free, no key |
| freecodecamp | rss | `freecodecamp.org/news/rss/` |
| stack exchange | api | `api.stackexchange.com/2.3/questions`, free, no key for light use |
| github search | api | `api.github.com/search/repositories`, topics like dsa, interview-prep |
| codeforces | api | `codeforces.com/api/recentActions`, contest list |
| lobsters | rss tags | algorithms, compsci, security, devtools, etc. |
| engineering blogs | rss | cloudflare, netflix, uber, stripe engineering feeds |
| your x analytics | manual csv | `import-x` exports from x analytics |

no hacker news, no bluesky, no google trends, no wikipedia, no paid x api, no scraping.

## install

```bash
cd trendscout
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
```

optional google trends (pytrends, unofficial, may rate limit):
```bash
.venv/bin/python -m pip install -e ".[dev,google-trends]"
```

## secrets

```bash
cp .env.example .env
```

never commit `.env`. keys from env or local `.env` only. nothing secret printed or cached.

### reddit optional (free oauth script app)

1. create free reddit account
2. create script app at `reddit.com/prefs/apps`
3. set in `.env`:
```
REDDIT_CLIENT_ID=
REDDIT_CLIENT_SECRET=
REDDIT_USERNAME=
REDDIT_PASSWORD=
REDDIT_USER_AGENT=trendscout/0.1 (personal use)
```

without keys, reddit skips gracefully (shows × in sources panel with reason).

## commands

```bash
# installed script
.venv/bin/trendscout scan "dsa"
.venv/bin/trendscout scan "system design"
.venv/bin/trendscout ideas "dsa"
.venv/bin/trendscout import-x path/to/export.csv
.venv/bin/trendscout mystats
.venv/bin/trendscout report "system design"
.venv/bin/trendscout watch "dsa" --every 60
.venv/bin/trendscout digest "system design" --save see-me.md
.venv/bin/trendscout ask "what's trending in system design"
.venv/bin/trendscout sources --test
.venv/bin/trendscout tui

# or from repo root without installing script
PYTHONPATH=. python3 -m trendscout scan "dsa"
```

optional `--config path/to/config.yaml`.

## categories (defined in config/categories.yaml)

- dsa — data structures, algorithms, leetcode, dp, graphs, interview prep
- system design — scalability, load balancer, caching, sharding, cap, queues
- databases — sql, postgres, indexes, transactions, normalization, query plans
- competitive — codeforces, atcoder, codechef, leetcode, contest, editorial
- ai — ml, deep learning, transformers, llm, fine-tuning, rag, embeddings
- devtools — cli, linter, ci/cd, debugging, vim, neovim, vscode, github
- security — appsec, cve, exploit, auth, encryption, xss, csrf, zero trust
- cloud — k8s, docker, serverless, aws, terraform, sre, ci/cd, gitops
- backend — api, rest, graphql, grpc, microservices, caching, auth, caching
- frontend — react, vue, svelte, css, html, js/ts, nextjs, performance
- web — full stack, webdev, html, css, js/ts, api, auth, routing
- os — linux, kernel, scheduling, memory, file systems, posix
- networking — tcp, udp, dns, http, tls, routing, grpc, quic, load balancer
- cs fundamentals — discrete math, automata, computability, compilers, type systems
- git — github, gitlab, branching, rebase, pr, monorepo, conventional commits
- career — internship, resume, interview, leetcode, roadmap, faang, for students

categories are config-driven in `config/categories.yaml`. each has 30+ keywords, exclude words, and per-category source lists (rss feeds, api endpoints, subreddits, etc.).

## tui (optional terminal ui)

black/white ledger layout, category tabs, ledger with heat/sparklines/arrows, brief pane with post angles.

```bash
.venv/bin/trendscout tui
```

keys: `j/k` move, `enter` brief, `o` open link, `c` copy angle, `r` rescan, `:` command, `?` help, `q` quit, `shift+tab` cycle modes.

categories as tabs: `all`, `dsa`, `system design`, `databases`, `competitive`, `ai`, `devtools`, `security`, `cloud`, `career`, etc.

plain text in command line → maps to category by lexicon. no raw keyword search. `:scan dsa`, `:ideas`, `:stats`, `:watch`, `:report`, `:import-x`, `:topic dsa`, `:sources`, `:theme`, `:history`, `:export`, `:digest`, `:help`, `:quit`.

no slash popup, no centered logo. one persistent screen. responsive down to 70x24.

## x analytics csv

export manually from x analytics. column names flexible.

recognized aliases:
- date/time: date, time, timestamp, created_at, posted at, post date
- text: text, tweet, content, post, body, full text
- impressions: impressions, views, view count, tweet impressions
- engagements: engagements, total engagements, interactions
- likes: likes, favorites, like count
- replies: replies, reply count
- reposts: reposts, retweets, retweet count, shares
- topic: topic, topics, tags, hashtags, category
- format: format, type, post type, tweet type

simple manual csv works:
```csv
date,text,impressions,likes,replies,reposts
2024-01-01,hello world,100,5,2,1
```

`engagements` falls back to likes+replies+reposts. engagement rate = engagements / impressions. hour grouping uses utc. `reports/` and `data.db*` gitignored.

## config

`config.yaml`: `cache_ttl_seconds` (default 900), `tui_use_digest` (default false), `topics`, `sources.*.enabled`, `sources.*.weight`, `scoring` weights.

`config/categories.yaml`: all categories with keywords, exclude words, per-category source lists.

## scoring

- normalize raw scores 0-1 per source
- trend = velocity 0.45 + recency 0.30 + cross_source 0.25
- velocity = score growth/hour from sqlite history; fallback to normalized score
- recency decays over 48h with half-life dampening
- cross-source keyword overlap boost (2+ sources)
- source weights multiply final score
- cache in `data.db`, ttl 900s default
- dedupe near-identical titles; 7-day seen penalty

## digest mode

`digest "category"` runs category-first:
1. fetch only that category's sources
2. filter every item through category lexicon
3. items matching no category dropped (no "other")
4. google trends, wikipedia, hacker news excluded from digest
5. per-category output: top 3 items with title, link, source, why trending, post angle
6. rising topics (3-5 phrases in multiple items) + content gaps
7. content gap ideas: questions with high comments/low upvotes, hot on reddit/hn but not medium/substack yet
8. mark items "news" or "evergreen" (evergreen good for threads/guides)
9. `--save see-me.md` appends only items above threshold, grouped by category with date, source, title, link, score, category, why, post angle

## tests

```bash
.venv/bin/python -m pytest
```

41 tests: scoring, clustering, csv parsing, mystats, tui, category lexicon, digest history. fixtures only, no network.

## known limitations

- medium tag feeds can return off-topic posts; excluded keywords help
- reddit rss may 403/429; backs off, continues without it
- substack bytebytego is system design, not dsa; category sources configured
- github search unauthenticated limited to 10 req/min
- stack exchange api light use free, no key
- no hacker news, no bluesky, no google trends, no wikipedia in digest
- reddit skips without oauth keys (shows reason in sources panel)
- x stats only from manual csv export; no paid api
- llm enhancement optional, not verified; templates default
- cross-source matching is keyword overlap, not semantic
- tui defaults to fast mode (`tui_use_digest: false`); set true in config.yaml for digest mode