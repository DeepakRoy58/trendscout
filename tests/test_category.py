from __future__ import annotations

import pytest

from trendscout.category import classify_category, load_categories, map_category, no_category_message

SPORTS = [
    "Georgia Tech couple",
    "Virginia Tech vs Miami",
    "Virginia Tech shooting",
    "Virginia Tech football score",
    "Texas Tech vs TCU",
    "Georgia Tech vs Virginia Tech",
    "celebrity wedding",
    "election results",
    "sports playoffs",
    "music festival",
]

SAMPLE_TITLES = {
    "system design": [
        "system design interview notes", "scalability patterns", "distributed systems essentials", "load balancer deep dive",
        "caching strategies", "sharding databases", "cap theorem explained", "consistent hashing", "message queue design",
        "event driven architecture", "microservices pitfalls", "high availability", "fault tolerance", "latency reduction",
        "throughput tuning", "reliability engineering", "architecture decision record", "database design", "api design",
        "rate limiting", "observability basics", "replication tradeoffs", "consensus protocols", "backpressure",
    ],
    "databases": [
        "sql indexing", "database transactions", "normalization forms", "query plan analysis", "postgres performance",
        "mysql replication", "sqlite internals", "redis caching", "mongodb sharding", "vector database", "acid vs base",
        "schema migration", "deadlock handling", "isolation levels", "concurrency control", "data modeling", "data warehouse",
        "dbt models", "query optimization", "join types", "elasticsearch search", "cassandra partitioning", "snowflake sql", "database indexes",
    ],
    "dsa": [
        "arrays", "linked list", "stack queue", "binary tree", "bst", "graph traversal", "dynamic programming",
        "recursion", "backtracking", "greedy algorithm", "sorting", "searching", "big o", "complexity", "heap",
        "hash table", "trie", "segment tree", "fenwick tree", "topological sort", "shortest path", "dfs", "bfs", "two pointers",
    ],
    "competitive": [
        "codeforces round", "atcoder contest", "codechef challenge", "leetcode contest", "editorial", "icpc regional",
        "competitive programming", "problem solving", "segment tree", "bitmask", "modular arithmetic", "combinatorics",
        "number theory", "string algorithms", "flow network", "dynamic programming", "rating", "practice", "cses", "kattis",
    ],
    "ai": [
        "machine learning", "deep learning", "neural network", "transformer", "llm", "fine tuning", "prompt engineering",
        "embeddings", "rag", "retrieval", "diffusion", "generative ai", "nlp", "computer vision", "reinforcement learning",
        "pytorch", "tensorflow", "hugging face", "inference", "scikit learn",
    ],
    "devtools": [
        "cli", "sdk", "linter", "formatter", "debugger", "profiler", "ci cd", "testing", "editor", "vim",
        "neovim", "vscode", "github", "git", "package manager", "terminal", "automation", "productivity", "code review", "bundler",
    ],
    "security": [
        "security", "vulnerability", "cve", "exploit", "authentication", "authorization", "oauth", "encryption",
        "cryptography", "tls", "xss", "csrf", "sql injection", "zero trust", "incident response", "pentest", "secure coding",
        "bug bounty", "appsec", "malware",
    ],
    "cloud": [
        "cloud", "devops", "kubernetes", "docker", "serverless", "aws", "azure", "gcp", "terraform", "infrastructure as code",
        "ci cd", "sre", "observability", "monitoring", "deployment", "orchestration", "microservices", "service mesh",
        "cloud native", "platform engineering",
    ],
    "career": [
        "internship", "resume", "interview", "coding interview", "system design interview", "roadmap", "job", "hiring",
        "recruiter", "portfolio", "projects", "cover letter", "networking", "salary", "negotiation", "career change",
        "student", "for students", "learning path", "remote work",
    ],
}

@pytest.mark.parametrize("title", SPORTS)
def test_sports_politics_celebrity_dropped(title):
    assert classify_category(title) is None

def test_no_other_category_exists():
    names = {c.name.lower() for c in load_categories()}
    assert "other" not in names

def test_reddit_is_not_a_category():
    assert map_category("reddit") is None
    assert "no category matches that" in no_category_message()
    assert "dsa" in no_category_message()
    assert "system design" in no_category_message()

def test_natural_phrases_map_to_category():
    assert map_category("sql").name == "databases"
    assert map_category("dsa").name == "dsa"
    assert map_category("system design").name == "system design"
    assert map_category("dp").name == "dsa"
    assert map_category("interview prep").name == "career"
    assert map_category("what's trending in system design").name == "system design"

@pytest.mark.parametrize("category,titles", list(SAMPLE_TITLES.items()))
def test_category_lexicon_sample_titles(category, titles):
    assert len(titles) >= 20
    matched = sum(1 for title in titles if classify_category(title) is not None and classify_category(title).name == category)
    assert matched >= 18, f"{category}: {matched}/{len(titles)}"
