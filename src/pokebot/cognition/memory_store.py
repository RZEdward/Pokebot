"""Layer 4 Three-Pillar Persistent Onboard SQLite Memory (`memory_store.py`).

Stores all personal & apartment knowledge privately on Hitmonlee's onboard NVMe SSD:
  1. Spatial & Object Map Memory  — where objects and rooms live (`water_bottle -> study_desk`)
  2. Episodic & Personal Memory   — Ross's preferences, Mandarin level, conversations, guests
  3. Procedural Skill Memory      — learned user corrections & demo episode links for VLA/RL
"""

from __future__ import annotations

import math
import re
import sqlite3
import threading
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

_LATIN_RE = re.compile(r"[a-z0-9_]+")
_CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")


def _tokenize(text: str) -> Counter[str]:
    """Bilingual tokenizer emitting Latin words PLUS CJK unigrams & bigrams so unspaced Mandarin recalls cleanly."""
    low = text.lower()
    tokens: list[str] = _LATIN_RE.findall(low)
    for run in _CJK_RUN_RE.findall(low):
        tokens.extend(list(run))
        for i in range(len(run) - 1):
            tokens.append(run[i : i + 2])
    return Counter(tokens)


def _cosine_sim(a: Counter[str], b: Counter[str]) -> float:
    if not a or not b:
        return 0.0
    common = set(a.keys()) & set(b.keys())
    dot = sum(a[k] * b[k] for k in common)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / max(1e-9, na * nb)


@dataclass(frozen=True)
class SpatialObjectRecord:
    object_name: str
    room_id: str
    xyz_m: tuple[float, float, float]
    confidence: float
    updated_at: float


@dataclass(frozen=True)
class EpisodicMemoryRecord:
    memory_id: int
    category: str  # preference | conversation | person | mandarin_progress | routine
    content: str
    importance: float
    created_at: float
    score: float = 0.0


@dataclass(frozen=True)
class ProceduralSkillRecord:
    skill_name: str
    note: str
    demo_episode_id: str
    recommended_grip_n: float
    updated_at: float


class PersistentMemoryStore:
    """Private onboard 3-pillar SQLite memory with lightweight semantic token recall."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path).resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._init_schema()

    def _init_schema(self) -> None:
        cur = self._conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS spatial_objects (
                object_name TEXT PRIMARY KEY,
                room_id TEXT NOT NULL,
                x_m REAL NOT NULL,
                y_m REAL NOT NULL,
                z_m REAL NOT NULL,
                confidence REAL NOT NULL,
                updated_at REAL NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS episodic_memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                content TEXT NOT NULL,
                importance REAL NOT NULL,
                created_at REAL NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS procedural_skills (
                skill_name TEXT PRIMARY KEY,
                note TEXT NOT NULL,
                demo_episode_id TEXT NOT NULL,
                recommended_grip_n REAL NOT NULL,
                updated_at REAL NOT NULL
            )
            """
        )
        self._conn.commit()

    # Pillar 1: Spatial & Object Map
    def remember_object_location(
        self,
        object_name: str,
        room_id: str,
        xyz_m: tuple[float, float, float] = (0.0, 0.0, 0.8),
        confidence: float = 0.9,
    ) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT OR REPLACE INTO spatial_objects(object_name, room_id, x_m, y_m, z_m, confidence, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (object_name.lower().strip(), room_id.lower().strip(), xyz_m[0], xyz_m[1], xyz_m[2], float(confidence), time.time()),
            )
            self._conn.commit()

    def find_object(self, object_name: str) -> SpatialObjectRecord | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT object_name, room_id, x_m, y_m, z_m, confidence, updated_at FROM spatial_objects WHERE object_name = ?",
                (object_name.lower().strip(),),
            ).fetchone()
        if not row:
            return None
        return SpatialObjectRecord(row[0], row[1], (row[2], row[3], row[4]), row[5], row[6])

    def list_objects(self) -> list[SpatialObjectRecord]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT object_name, room_id, x_m, y_m, z_m, confidence, updated_at FROM spatial_objects ORDER BY updated_at DESC"
            ).fetchall()
        return [SpatialObjectRecord(r[0], r[1], (r[2], r[3], r[4]), r[5], r[6]) for r in rows]

    # Pillar 2: Episodic & Personal Memory
    def add_episodic_memory(self, category: str, content: str, *, importance: float = 0.7) -> int:
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO episodic_memories(category, content, importance, created_at) VALUES (?, ?, ?, ?)",
                (category.lower().strip(), content.strip(), float(importance), time.time()),
            )
            self._conn.commit()
            return int(cur.lastrowid)

    def recall_episodic(self, query: str, *, top_k: int = 5) -> list[EpisodicMemoryRecord]:
        q_tok = _tokenize(query)
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, category, content, importance, created_at FROM episodic_memories ORDER BY id DESC LIMIT 500"
            ).fetchall()
        scored: list[EpisodicMemoryRecord] = []
        for r in rows:
            sim = _cosine_sim(q_tok, _tokenize(f"{r[1]} {r[2]}"))
            score = sim * 0.8 + float(r[3]) * 0.2
            if sim > 0.0 or not q_tok:
                scored.append(EpisodicMemoryRecord(r[0], r[1], r[2], r[3], r[4], round(score, 4)))
        scored.sort(key=lambda x: x.score, reverse=True)
        return scored[:top_k]

    # Pillar 3: Procedural Skill Memory
    def remember_procedure(
        self,
        skill_name: str,
        note: str,
        *,
        demo_episode_id: str = "",
        recommended_grip_n: float = 3.5,
    ) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT OR REPLACE INTO procedural_skills(skill_name, note, demo_episode_id, recommended_grip_n, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (skill_name.lower().strip(), note.strip(), demo_episode_id, float(recommended_grip_n), time.time()),
            )
            self._conn.commit()

    def get_procedure(self, skill_name: str) -> ProceduralSkillRecord | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT skill_name, note, demo_episode_id, recommended_grip_n, updated_at FROM procedural_skills WHERE skill_name = ?",
                (skill_name.lower().strip(),),
            ).fetchone()
        if not row:
            return None
        return ProceduralSkillRecord(row[0], row[1], row[2], row[3], row[4])

    def forget_episodic(self, keyword: str) -> int:
        """Owner-invoked privacy purge removing matching episodic memories from onboard SQLite."""
        with self._lock:
            cur = self._conn.execute("DELETE FROM episodic_memories WHERE LOWER(content) LIKE ?", (f"%{keyword.lower().strip()}%",))
            self._conn.commit()
            return int(cur.rowcount)

    def summary_counts(self) -> dict[str, int]:
        with self._lock:
            return {
                "spatial_objects": int(self._conn.execute("SELECT COUNT(*) FROM spatial_objects").fetchone()[0]),
                "episodic_memories": int(self._conn.execute("SELECT COUNT(*) FROM episodic_memories").fetchone()[0]),
                "procedural_skills": int(self._conn.execute("SELECT COUNT(*) FROM procedural_skills").fetchone()[0]),
            }

    def close(self) -> None:
        with self._lock:
            self._conn.close()
