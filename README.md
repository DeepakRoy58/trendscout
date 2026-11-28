<div align="center">
  <img width="128" height="128" alt="trend.png" src="https://github.com/user-attachments/assets/762f00ff-0f63-407f-9620-708f07272433" />


  <h1>Trendscout</h1>
  <p>a free personal trend scanner for developers and students. it shows what people are learning and writing about right now, ranks it, and suggests what you could post about.</p>

</div>

<h5 align="center">
  <a href="#what-works">what works</a> |
  <a href="#sources">sources</a> |
  <a href="#install">install</a> |
  <a href="#secrets">secrets</a> |
  <a href="#commands">commands</a> |
  <a href="#categories">categories</a> |
  <a href="#tui">tui</a> |
  <a href="#x-analytics-csv">x analytics</a> |
  <a href="#config">config</a> |
  <a href="#scoring">scoring</a> |
  <a href="#digest-mode">digest</a> |
  <a href="#tests">tests</a> |
  <a href="#known-limitations">limitations</a>
</h5>

$0 to run. no paid apis, no scraping, no x.com or twitter.com access. only free public rss, official apis, and your manual x analytics csv.

<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/0a129d39-fc3a-4aba-8f88-745a57b69625" />


## what works

- `scan "topic"`: fetch live trends from rss and apis, ranked with a score
- `ideas "topic"`: 5 post angles: hot take, thread, question, how-to, story
- `mystats`: best posts by impressions and engagement, best hours, topics, and formats from your x csv
- `report "topic"`: markdown report saved to `reports/YYYY-MM-DD-topic.md`
- `watch "topic" --every 60`: live re-scan, shows new and rising items only
- `import-x path/to/export.csv`: import your x analytics csv
- `digest "topic"`: category-first student and dev digest, can save to `see-me.md`
- `ask "phrase"`: natural language to category, then digest
- `sources --test`: test every feed and show http code, latency, and item count
- `tui`: black and white terminal ui with category tabs, ledger, and brief pane

## sources

free, public, and no keys required by default.

| source | type | notes |
|---|---|---|
| [medium](https://medium.com) | rss tags | `medium.com/feed/tag/{tag}`, multiple tags per category |
| [substack](https://substack.com) | rss feeds | bytebytego, pragmatic engineer, sebastian raschka, and more |
| [reddit](https://www.reddit.com) | rss subs | algorithms, leetcode, compsci, learnprogramming, and more (no oauth needed) |
| [dev.to](https://dev.to) | api | `dev.to/api/articles?tag={tag}&top=7`, free, no key |
| [freecodecamp](https://www.freecodecamp.org/news/) | rss | `freecodecamp.org/news/rss/` |
| [stack exchange](https://api.stackexchange.com/docs) | api | `api.stackexchange.com/2.3/questions`, free, no key for light use |
| [github search](https://docs.github.com/en/rest/search/search#search-repositories) | api | `api.github.com/search/repositories`, topics like dsa and interview-prep |
| [codeforces](https://codeforces.com/apiHelp) | api | `codeforces.com/api/recentActions`, contest list |
| [lobsters](https://lobste.rs) | rss tags | algorithms, compsci, security, devtools, and more |
| engineering blogs | rss | [cloudflare](https://blog.cloudflare.com), [netflix](https://netflixtechblog.com), [uber](https://www.uber.com/blog/engineering/), [stripe](https://stripe.com/blog/engineering) |
| your x analytics | manual csv | `import-x` reads your export from x analytics |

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

never commit `.env`. keys are read from the environment or a local `.env` only. nothing secret is printed or cached.

### reddit (optional, free oauth script app)

1. create a free reddit account
2. create a script app at [reddit.com/prefs/apps](https://www.reddit.com/prefs/apps)
3. set these in `.env`:

```
REDDIT_CLIENT_ID=
REDDIT_CLIENT_SECRET=
REDDIT_USERNAME=
REDDIT_PASSWORD=
REDDIT_USER_AGENT=trendscout/0.1 (personal use)
```

without keys, reddit skips gracefully and shows × in the sources panel with the reason.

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

# or from the repo root without installing the script
PYTHONPATH=. python3 -m trendscout scan "dsa"
```

optional `--config path/to/config.yaml`.

## categories

defined in `config/categories.yaml`.

- dsa: data structures, algorithms, leetcode, dp, graphs, interview prep
- system design: scalability, load balancer, caching, sharding, cap, queues
- databases: sql, postgres, indexes, transactions, normalization, query plans
- competitive: codeforces, atcoder, codechef, leetcode, contest, editorial
- ai: ml, deep learning, transformers, llm, fine-tuning, rag, embeddings
- devtools: cli, linter, ci/cd, debugging, vim, neovim, vscode, github
- security: appsec, cve, exploit, auth, encryption, xss, csrf, zero trust
- cloud: k8s, docker, serverless, aws, terraform, sre, ci/cd, gitops
- backend: api, rest, graphql, grpc, microservices, caching, auth
- frontend: react, vue, svelte, css, html, js/ts, nextjs, performance
- web: full stack, webdev, html, css, js/ts, api, auth, routing
- os: linux, kernel, scheduling, memory, file systems, posix
- networking: tcp, udp, dns, http, tls, routing, grpc, quic, load balancer
- cs fundamentals: discrete math, automata, computability, compilers, type systems
- git: github, gitlab, branching, rebase, pr, monorepo, conventional commits
- career: internship, resume, interview, leetcode, roadmap, faang, for students

categories are config-driven. each has 30+ keywords, exclude words, and its own source list (rss feeds, api endpoints, subreddits, and so on).

## tui

an optional black and white terminal ui: category tabs, a ledger with heat, sparklines, and arrows, and a brief pane with post angles.

```bash
.venv/bin/trendscout tui
```

keys: `j`/`k` move, `enter` brief, `o` open link, `c` copy angle, `r` rescan, `:` command, `?` help, `q` quit, `shift+tab` cycle modes.

category tabs: `all`, `dsa`, `system design`, `databases`, `competitive`, `ai`, `devtools`, `security`, `cloud`, `career`, and more.

plain text in the command line maps to a category by lexicon. there is no raw keyword search. commands: `:scan dsa`, `:ideas`, `:stats`, `:watch`, `:report`, `:import-x`, `:topic dsa`, `:sources`, `:theme`, `:history`, `:export`, `:digest`, `:help`, `:quit`.

one persistent screen, no slash popup, no centered logo. responsive down to 70x24.

## x analytics csv

export it manually from x analytics. column names are flexible.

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

a simple manual csv works too:

```csv
date,text,impressions,likes,replies,reposts
2024-01-01,hello world,100,5,2,1
```

`engagements` falls back to likes + replies + reposts. engagement rate = engagements / impressions. hour grouping uses utc. `reports/` and `data.db*` are gitignored.

## config

`config.yaml`: `cache_ttl_seconds` (default 900), `tui_use_digest` (default false), `topics`, `sources.*.enabled`, `sources.*.weight`, `scoring` weights.

`config/categories.yaml`: all categories with keywords, exclude words, and per-category source lists.

## scoring

- normalize raw scores to 0-1 per source
- trend = velocity 0.45 + recency 0.30 + cross_source 0.25
- velocity = score growth per hour from sqlite history, with a fallback to the normalized score
- recency decays over 48h with half-life dampening
- cross-source keyword overlap boost (2 or more sources)
- source weights multiply the final score
- cache in `data.db`, ttl 900s by default
- near-identical titles are deduped, and items seen in the last 7 days are penalized

## digest mode

`digest "category"` runs category-first:

1. fetch only that category's sources
2. filter every item through the category lexicon
3. items matching no category are dropped (there is no "other")
4. google trends, wikipedia, and hacker news are excluded from digest
5. per-category output: top 3 items with title, link, source, why it is trending, and a post angle
6. rising topics (3 to 5 phrases that appear in several items) and content gaps
7. content gap ideas: questions with high comments and low upvotes, topics that are hot on reddit but not on medium or substack yet
8. each item is marked "news" or "evergreen" (evergreen is good for threads and guides)
9. `--save see-me.md` appends only items above a threshold, grouped by category, with date, source, title, link, score, category, why, and post angle

## tests

```bash
.venv/bin/python -m pytest
```

41 tests: scoring, clustering, csv parsing, mystats, tui, category lexicon, digest history. fixtures only, no network.

## known limitations

- medium tag feeds can return off-topic posts, and exclude words help
- reddit rss may return 403 or 429, so trendscout backs off and continues without it
- the substack bytebytego feed is system design, not dsa, so category sources are configured per category
- github search without a token is limited to 10 requests per minute
- stack exchange api is free for light use with no key
- hacker news, bluesky, google trends, and wikipedia are not used in digest
- reddit is skipped without oauth keys and the reason shows in the sources panel
- x stats come only from a manual csv export, with no paid api
- llm enhancement is optional and not verified, so templates are the default
- cross-source matching is keyword overlap, not semantic
- the tui defaults to fast mode (`tui_use_digest: false`), and you can set it to true in `config.yaml` for digest mode
