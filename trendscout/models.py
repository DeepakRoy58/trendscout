from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@dataclass
class Item:
    source: str
    title: str
    url: str
    score: float
    comments: int
    created_at: str
    topic: str
    fetched_at: str

    def key(self) -> tuple[str, str, str]:
        return (self.source, self.url, self.topic)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "title": self.title,
            "url": self.url,
            "score": float(self.score),
            "comments": int(self.comments),
            "created_at": self.created_at,
            "topic": self.topic,
            "fetched_at": self.fetched_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Item":
        return cls(
            source=str(data["source"]),
            title=str(data["title"]),
            url=str(data["url"]),
            score=float(data["score"]),
            comments=int(data["comments"]),
            created_at=str(data["created_at"]),
            topic=str(data["topic"]),
            fetched_at=str(data["fetched_at"]),
        )


@dataclass
class ScoredItem:
    item: Item
    source_score: float
    velocity: float
    recency: float
    cross_source: float
    source_weight: float
    trend_score: float
    cluster_id: int
    cluster_sources: list[str]

    def to_dict(self) -> dict[str, Any]:
        data = self.item.to_dict()
        data.update(
            {
                "source_score": self.source_score,
                "velocity": self.velocity,
                "recency": self.recency,
                "cross_source": self.cross_source,
                "source_weight": self.source_weight,
                "trend_score": self.trend_score,
                "cluster_id": self.cluster_id,
                "cluster_sources": self.cluster_sources,
            }
        )
        return data
