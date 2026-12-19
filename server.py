#!/usr/bin/env python3
"""Recitilo · 记诵 —— local-first recitation & dictation coach.

Pure Python standard library: no pip install needed.
Run:  python server.py --open
"""
from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import os
import random
import re
import secrets
import sqlite3
import sys
import threading
import time
import traceback
import unicodedata
import webbrowser
from collections import defaultdict
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

APP_NAME = "Recitilo"
APP_VERSION = "1.0.0"


def _resolve_dirs() -> tuple[Path, Path]:
    """返回 (只读资源目录, 可写应用目录)；PyInstaller 打包后二者分离。"""
    if getattr(sys, "frozen", False):
        bundle = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
        return bundle, Path(sys.executable).resolve().parent
    root = Path(__file__).resolve().parent
    return root, root


BUNDLE_DIR, APP_DIR = _resolve_dirs()
WEB_DIR = BUNDLE_DIR / "web"
DATA_DIR = BUNDLE_DIR / "data"
CONTENT_DIR = BUNDLE_DIR / "content"
DEFAULT_DB = APP_DIR / "data" / "recitilo.db"

WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
CARD_LABELS = {
    "cloze": "挖空默写",
    "note": "课下注释",
    "fill": "生僻字填空",
    "prompt": "理解性默写",
    "char": "易错字",
    "word": "单词",
}
MODE_TO_CARD = {
    "cloze": "cloze",
    "note": "note",
    "fill": "fill",
    "prompt": "prompt",
    "char": "char",
    "hard": "hard",
    "word_en": "word",
    "word_zh": "word",
}
DEFAULT_SETTINGS = {"daily_goal": 20, "new_limit": 8}

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS decks (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    kind TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    builtin INTEGER NOT NULL DEFAULT 0,
    order_no INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS items (
    id TEXT PRIMARY KEY,
    deck_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    order_no INTEGER NOT NULL DEFAULT 0,
    title TEXT NOT NULL,
    author TEXT NOT NULL DEFAULT '',
    dynasty TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT '',
    volume TEXT NOT NULL DEFAULT '',
    syllabus INTEGER NOT NULL DEFAULT 0,
    difficulty REAL NOT NULL DEFAULT 3,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (deck_id) REFERENCES decks(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_items_deck ON items(deck_id, order_no);
CREATE TABLE IF NOT EXISTS cards (
    item_id TEXT NOT NULL,
    card_type TEXT NOT NULL,
    card_key TEXT NOT NULL,
    ease REAL NOT NULL DEFAULT 2.5,
    interval INTEGER NOT NULL DEFAULT 0,
    due_date TEXT NOT NULL,
    reps INTEGER NOT NULL DEFAULT 0,
    lapses INTEGER NOT NULL DEFAULT 0,
    last_grade INTEGER,
    last_review TEXT,
    streak INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (item_id, card_type, card_key)
);
CREATE TABLE IF NOT EXISTS checkins (
    date TEXT PRIMARY KEY,
    reviews INTEGER NOT NULL DEFAULT 0,
    correct INTEGER NOT NULL DEFAULT 0,
    duration_sec REAL NOT NULL DEFAULT 0,
    created_at TEXT,
    updated_at TEXT
);
CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    date TEXT NOT NULL,
    deck_id TEXT NOT NULL,
    item_id TEXT NOT NULL,
    card_type TEXT NOT NULL,
    card_key TEXT NOT NULL,
    mode TEXT NOT NULL,
    grade INTEGER NOT NULL,
    correct INTEGER NOT NULL,
    duration_ms INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_activity_deck_date ON activity(deck_id, date);
CREATE INDEX IF NOT EXISTS idx_activity_date ON activity(date);
"""


class APIError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


# ---------------------------------------------------------------------------
# Small utilities
# ---------------------------------------------------------------------------

def today_str() -> str:
    return date.today().isoformat()


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def normalize_answer(text) -> str:
    text = unicodedata.normalize("NFKC", str(text or "")).lower()
    return re.sub(r"[^\u3400-\u9fff\U00020000-\U0002ffffa-z0-9]", "", text)


def answer_ok(value: str, alternatives) -> bool:
    value_n = normalize_answer(value)
    return any(value_n and value_n == normalize_answer(alt) for alt in alternatives)


def word_variants(word: str) -> list[str]:
    w = word.strip()
    out = [w]

    def add(x: str) -> None:
        if x and x.lower() not in {y.lower() for y in out}:
            out.append(x)

    lw = w.lower()
    if lw.endswith("ize"):
        add(w[:-3] + "ise")
    elif lw.endswith("ise"):
        add(w[:-3] + "ize")
    if lw.endswith("izes"):
        add(w[:-4] + "ises")
    elif lw.endswith("ises"):
        add(w[:-4] + "izes")
    if lw.endswith("ized"):
        add(w[:-3] + "ised")
    elif lw.endswith("ised"):
        add(w[:-3] + "ized")
    if lw.endswith("izing"):
        add(w[:-3] + "ising")
    elif lw.endswith("ising"):
        add(w[:-3] + "izing")
    return out


def split_long_sentence(sentence: str, limit: int = 44) -> list[str]:
    if len(sentence) <= limit:
        return [sentence]
    clauses = re.findall(r"[^，：]+[，：]?|[，：]", sentence)
    if "".join(clauses) != sentence:
        return [sentence]
    chunks: list[str] = []
    buf = ""
    for clause in clauses:
        if buf and len(buf) + len(clause) > limit:
            chunks.append(buf)
            buf = clause
        else:
            buf += clause
    if buf:
        chunks.append(buf)
    return chunks or [sentence]


def split_segments(paragraphs: list[str]) -> list[str]:
    segments: list[str] = []
    sentence_re = re.compile(r"[^。！？；]+[。！？；]+[”’」』）]*|[^。！？；]+$")
    for para in paragraphs:
        clean = re.sub(r"\s+", " ", para).strip()
        if not clean:
            continue
        parts = [s.strip() for s in sentence_re.findall(clean) if s.strip()]
        if "".join(parts) != clean:
            segments.append(clean)
            continue
        for sentence in parts:
            segments.extend(split_long_sentence(sentence))
    return segments or paragraphs


def custom_hard_chars(text: str, hard_pool: dict) -> list[dict]:
    chars = []
    for ch, info in hard_pool.items():
        if ch in text:
            chars.append({"char": ch, "pinyin": info["pinyin"], "meaning": info["meaning"]})
    chars.sort(key=lambda c: text.index(c["char"]))
    return chars


def load_hard_pool() -> dict:
    try:
        corpus = json.loads((DATA_DIR / "corpus.json").read_text(encoding="utf-8"))
        return corpus.get("hardPool") or {}
    except (OSError, ValueError):
        return {}


_SENTENCE_HINTS: dict | None = None
_SENTENCE_FREQ: dict | None = None


def _load_content_json(name: str) -> dict:
    try:
        return json.loads((CONTENT_DIR / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"items": {}}


def load_sentence_hints() -> dict:
    global _SENTENCE_HINTS
    if _SENTENCE_HINTS is None:
        _SENTENCE_HINTS = _load_content_json("sentence_hints.json")
    return _SENTENCE_HINTS


def load_sentence_freq() -> dict:
    global _SENTENCE_FREQ
    if _SENTENCE_FREQ is None:
        _SENTENCE_FREQ = _load_content_json("sentence_freq.json")
    return _SENTENCE_FREQ


def _library_entry(lib: dict, item_id: str, seg_idx: int, segment: str) -> dict | None:
    entry = (lib.get("items") or {}).get(item_id)
    if not entry:
        return None
    segments = entry.get("segments") or []
    if 0 <= seg_idx < len(segments) and segments[seg_idx] == segment:
        return entry
    return None


def _derive_prompt_hint(q: str) -> str:
    q = (q or "").strip()
    q = re.sub(r"^《[^》]+》[^，。]*[，。]?", "", q)
    q = re.sub(r"^(?:[^，。]{1,12})中[，。]?", "", q)
    q = re.sub(r"“[^”]*____[^”]*”", "……", q)
    q = re.sub(r"____[，、]?____", "……", q)
    q = q.replace("____", "……")
    q = re.sub(r"^两句(?:是)?[：:]", "", q)
    q = re.sub(r"^[，、。；：\s]+", "", q)
    return q.strip()


def _prompt_for_segment(content: dict, seg_norm: str) -> str:
    for prompt in content.get("prompts") or []:
        for alts in prompt.get("answers") or []:
            alt_list = alts if isinstance(alts, list) else [alts]
            if any(normalize_answer(a) and normalize_answer(a) in seg_norm for a in alt_list):
                return str(prompt.get("q") or "")
    return ""


def cloze_weight(item: dict, seg_idx: int, segment: str) -> float:
    entry = _library_entry(load_sentence_freq(), item["id"], seg_idx, segment)
    if entry is not None:
        weights = entry.get("weights") or []
        if seg_idx < len(weights):
            return float(weights[seg_idx])
    content = item["content"]
    seg_norm = normalize_answer(segment)
    if _prompt_for_segment(content, seg_norm):
        return 3.0
    segments = content.get("segments") or []
    if seg_idx in (0, len(segments) - 1) or len(seg_norm) <= 6:
        return 0.4
    return 1.0


def cloze_hint(item: dict, seg_idx: int, segment: str) -> str:
    content = item["content"]
    entry = _library_entry(load_sentence_hints(), item["id"], seg_idx, segment)
    if entry is not None:
        hints = entry.get("hints") or []
        if seg_idx < len(hints) and hints[seg_idx]:
            return str(hints[seg_idx])
    segments = content.get("segments") or []
    translation = content.get("translation") or []
    if len(translation) == len(segments) and seg_idx < len(translation) and str(translation[seg_idx]).strip():
        return str(translation[seg_idx]).strip()
    seg_norm = normalize_answer(segment)
    q = _prompt_for_segment(content, seg_norm)
    if q:
        hint = _derive_prompt_hint(q)
        if hint:
            return hint
    notes = []
    for ann in content.get("annotations") or []:
        if isinstance(ann, dict):
            term = normalize_answer(ann.get("term") or "")
            exp = str(ann.get("answer") or "").strip()
            if term and exp and term in seg_norm:
                notes.append(exp)
    for raw in content.get("notes") or []:
        if "：" in raw:
            term, exp = raw.split("：", 1)
            if normalize_answer(term) and normalize_answer(term) in seg_norm:
                notes.append(exp.strip())
    if notes:
        return "；".join(dict.fromkeys(notes))
    return ""


def filter_valid_prompts(prompts: list[dict], text: str) -> list[dict]:
    """Keep only prompts whose every blank still occurs in the edited text."""
    hay = normalize_answer(text)
    out: list[dict] = []
    for p in prompts:
        answers = p.get("answers") or []
        if not answers:
            continue
        ok = True
        for alts in answers:
            alt_list = alts if isinstance(alts, list) else [alts]
            if not any(normalize_answer(str(a)) and normalize_answer(str(a)) in hay for a in alt_list):
                ok = False
                break
        if ok:
            out.append(p)
    return out


def auto_prompts(title: str, segments: list[str]) -> list[dict]:
    prompts: list[dict] = []
    if not segments:
        return prompts
    prompts.append({"q": f"请默写《{title}》的开篇：", "answers": [[segments[0]]], "tip": "自定义文本 · 上下文默写"})
    for idx in range(1, len(segments)):
        prev = segments[idx - 1]
        if len(prev) > 46:
            prev = "……" + prev[-24:]
        prompts.append(
            {
                "q": f"请根据上下文，补写《{title}》中的下一句：“{prev}”之后是：",
                "answers": [[segments[idx]]],
                "tip": "自定义文本 · 上下文默写",
            }
        )
    return prompts


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

def open_db(db_path: Path | str | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path or DEFAULT_DB), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 8000")
    return conn


def init_db(db_path: Path | str | None = None) -> None:
    path = Path(db_path or DEFAULT_DB)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.executescript("PRAGMA journal_mode = WAL;" + SCHEMA)
    conn.row_factory = sqlite3.Row
    for key, value in DEFAULT_SETTINGS.items():
        conn.execute("INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)", (key, json.dumps(value)))
    count = conn.execute("SELECT COUNT(*) FROM decks").fetchone()[0]
    if count == 0:
        seed_builtin(conn)
    conn.commit()
    conn.close()


def seed_builtin(conn: sqlite3.Connection) -> None:
    corpus = json.loads((DATA_DIR / "corpus.json").read_text(encoding="utf-8"))
    english = json.loads((DATA_DIR / "english.json").read_text(encoding="utf-8"))
    now = now_iso()
    conn.execute(
        "INSERT INTO decks(id, name, kind, description, builtin, order_no, created_at) VALUES (?,?,?,?,?,?,?)",
        ("poems", "高中古诗文", "poem", corpus["meta"].get("description", "高中必背古诗文"), 1, 0, now),
    )
    conn.execute(
        "INSERT INTO decks(id, name, kind, description, builtin, order_no, created_at) VALUES (?,?,?,?,?,?,?)",
        ("english", "英语单词", "word", english["meta"].get("description", "高考核心词汇"), 1, 1, now),
    )
    for idx, item in enumerate(corpus["items"]):
        content = {
            k: v
            for k, v in item.items()
            if k not in ("id", "title", "author", "dynasty", "volume", "category", "syllabus", "difficulty")
        }
        conn.execute(
            """INSERT INTO items(id, deck_id, kind, order_no, title, author, dynasty, category, volume,
                                 syllabus, difficulty, content, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                item["id"],
                "poems",
                "poem",
                idx,
                item["title"],
                item.get("author", ""),
                item.get("dynasty", ""),
                item.get("category", ""),
                item.get("volume", ""),
                1 if item.get("syllabus") else 0,
                float(item.get("difficulty") or 3),
                json.dumps(content, ensure_ascii=False, separators=(",", ":")),
                now,
            ),
        )
    for idx, word in enumerate(english["words"]):
        item_id = f"en-{idx + 1:03d}"
        conn.execute(
            """INSERT INTO items(id, deck_id, kind, order_no, title, author, dynasty, category, volume,
                                 syllabus, difficulty, content, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                item_id,
                "english",
                "word",
                idx,
                word["word"],
                "",
                "",
                "高考核心词汇",
                "",
                0,
                2.0,
                json.dumps(word, ensure_ascii=False, separators=(",", ":")),
                now,
            ),
        )


def load_settings(conn: sqlite3.Connection) -> dict:
    out = dict(DEFAULT_SETTINGS)
    for row in conn.execute("SELECT key, value FROM settings").fetchall():
        try:
            out[row["key"]] = json.loads(row["value"])
        except (TypeError, ValueError):
            out[row["key"]] = row["value"]
    try:
        out["daily_goal"] = int(clamp(float(out.get("daily_goal", 20)), 1, 500))
    except (TypeError, ValueError):
        out["daily_goal"] = 20
    try:
        out["new_limit"] = int(clamp(float(out.get("new_limit", 8)), 0, 100))
    except (TypeError, ValueError):
        out["new_limit"] = 8
    return out


def get_deck(conn: sqlite3.Connection, deck_id: str | None, fallback: bool = False) -> dict:
    if deck_id:
        row = conn.execute("SELECT * FROM decks WHERE id = ?", (deck_id,)).fetchone()
        if row:
            return dict(row)
        if not fallback:
            raise APIError(404, "词库不存在")
        fallback = True
    row = conn.execute("SELECT * FROM decks ORDER BY order_no, created_at, id LIMIT 1").fetchone()
    if not row:
        raise APIError(404, "还没有词库")
    return dict(row)


def load_items(conn: sqlite3.Connection, deck_id: str) -> list[dict]:
    rows = conn.execute("SELECT * FROM items WHERE deck_id = ? ORDER BY order_no, created_at, id", (deck_id,)).fetchall()
    items = []
    for row in rows:
        item = dict(row)
        item["content"] = json.loads(item["content"])
        items.append(item)
    return items


def load_cards_by_item(conn: sqlite3.Connection, item_ids: list[str]) -> dict[str, dict[tuple[str, str], dict]]:
    out: dict[str, dict[tuple[str, str], dict]] = defaultdict(dict)
    if not item_ids:
        return out
    for start in range(0, len(item_ids), 400):
        chunk = item_ids[start:start + 400]
        qs = ",".join("?" for _ in chunk)
        rows = conn.execute(f"SELECT * FROM cards WHERE item_id IN ({qs})", chunk).fetchall()
        for row in rows:
            r = dict(row)
            out[r["item_id"]][(r["card_type"], r["card_key"])] = r
    return out


# ---------------------------------------------------------------------------
# SRS, progress, check-in
# ---------------------------------------------------------------------------

def item_slots(item: dict) -> list[tuple[str, str, object]]:
    """All possible cards for an item as (card_type, card_key, payload)."""
    content = item["content"]
    if item["kind"] == "word":
        return [("word", "0", content)]
    slots: list[tuple[str, str, object]] = []
    segments = content.get("segments") or []
    for idx, seg in enumerate(segments):
        slots.append(("cloze", str(idx), seg))
    for fd in fill_defs(item):
        slots.append(("fill", fd["key"], fd))
    for idx, prompt in enumerate(content.get("prompts") or []):
        slots.append(("prompt", str(idx), prompt))
    for hc in content.get("hardChars") or []:
        slots.append(("char", hc["char"], hc))
    for idx, ann in enumerate(content.get("annotations") or []):
        if isinstance(ann, dict) and ann.get("term"):
            slots.append(("note", str(idx), ann))
    return slots


def is_mastered(card: dict | None) -> bool:
    return bool(card and card.get("last_grade") is not None and card["last_grade"] >= 2 and card["interval"] >= 7)


def mastery_value(card: dict | None) -> float:
    if not card or not card.get("reps"):
        return 0.0
    if is_mastered(card):
        return 1.0
    if card.get("last_grade") is not None and card["last_grade"] >= 2:
        return min(0.75, 0.30 + 0.06 * min(int(card.get("interval") or 0), 7))
    return 0.15


def item_progress(item: dict, item_cards: dict, today: str) -> dict:
    slots = item_slots(item)
    valid = {(t, k) for t, k, _ in slots}
    total = len(slots)
    mastered = learning = due = weak = scheduled = 0
    msum = 0.0
    for key, card in item_cards.items():
        if key not in valid:
            continue
        scheduled += 1
        msum += mastery_value(card)
        if is_mastered(card):
            mastered += 1
        else:
            learning += 1
        if card.get("due_date", "9999-12-31") <= today:
            due += 1
        if card.get("last_grade") is not None and card["last_grade"] <= 1:
            weak += 1
    if total == 0:
        percent = 0
    elif mastered == total:
        percent = 100
    else:
        percent = min(99, int(round(100 * msum / total)))
    return {
        "total": total,
        "scheduled": scheduled,
        "new": total - scheduled,
        "mastered": mastered,
        "learning": learning,
        "due": due,
        "weak": weak,
        "percent": percent,
    }


def deck_metrics(conn: sqlite3.Connection, deck: dict, today: str | None = None) -> dict:
    today = today or today_str()
    items = load_items(conn, deck["id"])
    cards_by_item = load_cards_by_item(conn, [it["id"] for it in items])
    per_item: dict[str, dict] = {}
    by_type: dict[str, dict] = {
        t: {"total": 0, "scheduled": 0, "new": 0, "mastered": 0, "learning": 0, "due": 0, "weak": 0, "_msum": 0.0}
        for t in CARD_LABELS
    }
    sum_mastery = 0.0
    total = mastered = learning = scheduled = due = weak = 0
    for item in items:
        ic = cards_by_item.get(item["id"], {})
        prog = item_progress(item, ic, today)
        per_item[item["id"]] = prog
        valid = {(t, k) for t, k, _ in item_slots(item)}
        total += prog["total"]
        scheduled += prog["scheduled"]
        mastered += prog["mastered"]
        learning += prog["learning"]
        due += prog["due"]
        weak += prog["weak"]
        for t, k, _ in item_slots(item):
            by_type[t]["total"] += 1
        for key, card in ic.items():
            if key not in valid:
                continue
            t = key[0]
            b = by_type[t]
            b["scheduled"] += 1
            if is_mastered(card):
                b["mastered"] += 1
            else:
                b["learning"] += 1
            if card.get("due_date", "9999-12-31") <= today:
                b["due"] += 1
            if card.get("last_grade") is not None and card["last_grade"] <= 1:
                b["weak"] += 1
            b["_msum"] += mastery_value(card)
            sum_mastery += mastery_value(card)
    for b in by_type.values():
        b["new"] = b["total"] - b["scheduled"]
        if b["total"] == 0:
            b["percent"] = 0
        elif b["mastered"] == b["total"]:
            b["percent"] = 100
        else:
            b["percent"] = min(99, int(round(100 * b.pop("_msum") / b["total"])))
        b.pop("_msum", None)
    if total == 0:
        overall_percent = 0
    elif mastered == total:
        overall_percent = 100
    else:
        overall_percent = min(99, int(round(100 * sum_mastery / total)))
    overall = {
        "total": total,
        "scheduled": scheduled,
        "new": total - scheduled,
        "mastered": mastered,
        "learning": learning,
        "due": due,
        "weak": weak,
        "percent": overall_percent,
    }
    return {"items": items, "cards_by_item": cards_by_item, "per_item": per_item, "by_type": by_type, "overall": overall}


def task_list(deck: dict, by_type: dict) -> list[dict]:
    if deck["kind"] == "word":
        keys = ["word"]
    else:
        keys = ["cloze", "note", "fill", "prompt", "char"]
    tasks = []
    for key in keys:
        b = by_type.get(key, {})
        if key in ("char", "fill", "note") and b.get("total", 0) == 0:
            continue
        tasks.append(
            {
                "key": key,
                "label": CARD_LABELS[key],
                "mode": "word_en" if key == "word" else key,
                "total": b.get("total", 0),
                "due": b.get("due", 0),
                "new": b.get("new", 0),
                "mastered": b.get("mastered", 0),
                "learning": b.get("learning", 0),
                "scheduled": b.get("scheduled", 0),
                "percent": b.get("percent", 0),
            }
        )
    return tasks


def streak_info(conn: sqlite3.Connection) -> tuple[int, int]:
    days = {r["date"] for r in conn.execute("SELECT date FROM checkins WHERE reviews > 0").fetchall()}
    if not days:
        return 0, 0
    cur_day = date.today()
    if cur_day.isoformat() not in days:
        cur_day -= timedelta(days=1)
    current = 0
    while cur_day.isoformat() in days:
        current += 1
        cur_day -= timedelta(days=1)
    longest = 0
    prev = None
    run = 0
    for ds in sorted(days):
        try:
            d = date.fromisoformat(ds)
        except ValueError:
            continue
        if prev is not None and (d - prev).days == 1:
            run += 1
        else:
            run = 1
        longest = max(longest, run)
        prev = d
    return current, longest


def today_summary(conn: sqlite3.Connection) -> dict:
    today = today_str()
    row = conn.execute("SELECT * FROM checkins WHERE date = ?", (today,)).fetchone()
    settings = load_settings(conn)
    goal = settings["daily_goal"]
    reviews = int(row["reviews"]) if row else 0
    correct = int(row["correct"]) if row else 0
    duration_sec = float(row["duration_sec"]) if row else 0.0
    current_streak, longest = streak_info(conn)
    return {
        "date": today,
        "reviews": reviews,
        "correct": correct,
        "duration_sec": round(duration_sec, 1),
        "goal": goal,
        "goal_percent": min(100, int(round(100 * reviews / goal))) if goal > 0 else 0,
        "checked_in": reviews > 0,
        "goal_met": reviews >= goal,
        "streak": current_streak,
        "longest_streak": longest,
        "new_limit": settings["new_limit"],
    }


def activity7(conn: sqlite3.Connection, deck_id: str) -> list[dict]:
    today = date.today()
    start = today - timedelta(days=6)
    rows = conn.execute(
        """SELECT date, COUNT(*) AS n, SUM(correct) AS c, SUM(duration_ms) AS ms
           FROM activity WHERE deck_id = ? AND date >= ? AND date <= ?
           GROUP BY date""",
        (deck_id, start.isoformat(), today.isoformat()),
    ).fetchall()
    by_date = {r["date"]: r for r in rows}
    out = []
    for offset in range(7):
        d = start + timedelta(days=offset)
        r = by_date.get(d.isoformat())
        out.append(
            {
                "date": d.isoformat(),
                "short": f"{d.month}/{d.day}",
                "weekday": WEEKDAYS[d.weekday()],
                "count": int(r["n"]) if r else 0,
                "correct": int(r["c"] or 0) if r else 0,
                "minutes": round((int(r["ms"] or 0) if r else 0) / 60000.0, 1),
                "is_today": d == today,
            }
        )
    return out


def make_item_summary(item: dict, prog: dict) -> dict:
    content = item["content"]
    if item["kind"] == "word":
        excerpt = content.get("meaning", "")
        subtitle = content.get("phonetic", "")
        extra = {
            "word": content.get("word") or item["title"],
            "phonetic": content.get("phonetic", ""),
            "pos": content.get("pos", ""),
            "meaning": content.get("meaning", ""),
        }
        segment_count = prompt_count = hard_count = annotation_count = 0
    else:
        full = "".join(content.get("text") or [])
        excerpt = full[:42] + ("…" if len(full) > 42 else "")
        subtitle = content.get("dynasty", "")
        extra = {}
        segment_count = len(content.get("segments") or [])
        prompt_count = len(content.get("prompts") or [])
        hard_count = len(content.get("hardChars") or [])
        annotation_count = len(content.get("annotations") or [])
    return {
        "id": item["id"],
        "deck_id": item["deck_id"],
        "kind": item["kind"],
        "title": item["title"],
        "author": item.get("author", ""),
        "dynasty": item.get("dynasty", ""),
        "category": item.get("category", ""),
        "volume": item.get("volume", ""),
        "syllabus": bool(item.get("syllabus")),
        "difficulty": item.get("difficulty", 3),
        "excerpt": excerpt,
        "subtitle": subtitle,
        "segmentCount": segment_count,
        "promptCount": prompt_count,
        "hardCount": hard_count,
        "annotationCount": annotation_count,
        "progress": prog,
        "due": prog["due"],
        "extra": extra,
    }


def deck_brief(conn: sqlite3.Connection, deck: dict, today: str | None = None) -> dict:
    m = deck_metrics(conn, deck, today)
    return {
        "id": deck["id"],
        "name": deck["name"],
        "kind": deck["kind"],
        "description": deck.get("description", ""),
        "builtin": bool(deck.get("builtin")),
        "itemCount": len(m["items"]),
        "total": m["overall"]["total"],
        "mastered": m["overall"]["mastered"],
        "due": m["overall"]["due"],
        "new": m["overall"]["new"],
        "percent": m["overall"]["percent"],
        "overall": m["overall"],
        "tasks": task_list(deck, m["by_type"]),
    }


# ---------------------------------------------------------------------------
# Session generation
# ---------------------------------------------------------------------------

def build_candidates(items: list[dict], mode: str) -> list[dict]:
    ctype = MODE_TO_CARD[mode]
    candidates: list[dict] = []
    seq = 0
    for order, item in enumerate(items):
        if ctype == "word":
            if item["kind"] != "word":
                continue
            candidates.append({"item": item, "ctype": "word", "key": "0", "payload": item["content"], "order": order, "pos": seq})
            seq += 1
            continue
        if item["kind"] not in ("poem", "text"):
            continue
        content = item["content"]
        if ctype == "cloze":
            for idx, seg in enumerate(content.get("segments") or []):
                candidates.append(
                    {
                        "item": item,
                        "ctype": ctype,
                        "key": str(idx),
                        "payload": seg,
                        "order": order,
                        "pos": seq,
                        "weight": cloze_weight(item, idx, seg),
                    }
                )
                seq += 1
        elif ctype == "note":
            for idx, ann in enumerate(content.get("annotations") or []):
                if isinstance(ann, dict) and ann.get("term"):
                    candidates.append({"item": item, "ctype": ctype, "key": str(idx), "payload": ann, "order": order, "pos": seq})
                    seq += 1
        elif ctype == "fill":
            for fd in fill_defs(item):
                candidates.append({"item": item, "ctype": ctype, "key": fd["key"], "payload": fd, "order": order, "pos": seq})
                seq += 1
        elif ctype == "hard":
            for fd in fill_defs(item):
                candidates.append({"item": item, "ctype": "fill", "key": fd["key"], "payload": fd, "order": order, "pos": seq})
                seq += 1
            for hc in content.get("hardChars") or []:
                candidates.append({"item": item, "ctype": "char", "key": hc["char"], "payload": hc, "order": order, "pos": seq})
                seq += 1
        elif ctype == "prompt":
            for idx, prompt in enumerate(content.get("prompts") or []):
                candidates.append({"item": item, "ctype": ctype, "key": str(idx), "payload": prompt, "order": order, "pos": seq})
                seq += 1
        elif ctype == "char":
            for hc in content.get("hardChars") or []:
                candidates.append({"item": item, "ctype": ctype, "key": hc["char"], "payload": hc, "order": order, "pos": seq})
                seq += 1
    return candidates


def interleave_new(cands: list[dict], cap: int) -> list[dict]:
    if cap <= 0:
        return []
    queues: dict[str, list[dict]] = {}
    for c in cands:
        queues.setdefault(c["item"]["id"], []).append(c)
    qs = list(queues.values())
    out: list[dict] = []
    idx = 0
    while len(out) < cap:
        progressed = False
        for q in qs:
            if idx < len(q) and len(out) < cap:
                out.append(q[idx])
                progressed = True
        if not progressed:
            break
        idx += 1
    return out


def weighted_order(pool: list[dict], rng: random.Random) -> list[dict]:
    """Weighted random order without replacement (key sentences surface more often)."""
    keyed = []
    for idx, c in enumerate(pool):
        weight = max(0.05, float(c.get("weight", 1.0)))
        keyed.append((rng.random() ** (1.0 / weight), idx, c))
    keyed.sort(key=lambda x: (x[0], -x[1]), reverse=True)
    return [c for _, _, c in keyed]


def _priority_key(c: dict) -> tuple:
    return (-float(c.get("weight", 1.0)), c["order"], c["pos"])


def select_candidates(
    candidates: list[dict],
    cards_by_item: dict,
    scope: str,
    count: int,
    shuffle: bool,
    new_limit: int,
    today: str,
    rng: random.Random,
) -> tuple[list[dict], int]:
    for c in candidates:
        c["card"] = cards_by_item.get(c["item"]["id"], {}).get((c["ctype"], c["key"]))

    limit = count if count > 0 else 10 ** 9
    due_list = [c for c in candidates if c["card"] and c["card"]["due_date"] <= today]
    due_list.sort(key=lambda c: (c["card"]["due_date"], _priority_key(c)))
    new_list = sorted((c for c in candidates if not c["card"]), key=_priority_key)
    weak_list = [c for c in candidates if c["card"] and c["card"].get("last_grade") is not None and c["card"]["last_grade"] <= 1]
    weak_list.sort(key=lambda c: (c["card"]["last_grade"], _priority_key(c)))

    if scope == "smart":
        selected = due_list[:limit]
        if len(selected) < limit and new_limit > 0:
            selected += interleave_new(new_list, min(new_limit, limit - len(selected)))
        available = len(due_list) + min(len(new_list), new_limit)
        if shuffle and selected:
            rng.shuffle(selected)
        return selected, available
    if scope == "due":
        pool = weighted_order(due_list, rng) if shuffle else list(due_list)
        available = len(pool)
        return pool[:limit], available
    if scope == "weak":
        pool = weighted_order(weak_list, rng) if shuffle else list(weak_list)
        available = len(pool)
        return pool[:limit], available
    if scope == "new":
        pool = interleave_new(new_list, 10 ** 9)
        available = len(pool)
        if shuffle:
            pool = weighted_order(pool, rng)
        return pool[:limit], available
    if scope == "all":
        pool = weighted_order(list(candidates), rng) if shuffle else list(candidates)
        available = len(pool)
        return pool[:limit], available
    raise APIError(400, "未知的练习范围")


def split_clauses(segment: str) -> list[str]:
    clauses = re.findall(r"[^，；：、]+[，；：、]?|[，；：、]", segment)
    if "".join(clauses) != segment:
        return [segment]
    return clauses or [segment]


def fill_defs(item: dict) -> list[dict]:
    """Clauses that contain at least one hard character, keyed by segment:clause.

    Used by the 生僻字 context-fill mode: the target clause is blanked while the
    neighbouring clauses stay visible as 上句 / 下句.
    """
    if item.get("kind") == "word":
        return []
    content = item["content"]
    hard_chars = [h for h in (content.get("hardChars") or []) if h.get("char")]
    if not hard_chars:
        return []
    out: list[dict] = []
    for seg_idx, seg in enumerate(content.get("segments") or []):
        clauses = split_clauses(seg)
        for clause_idx, clause in enumerate(clauses):
            hits = sorted((h for h in hard_chars if h["char"] in clause), key=lambda h: clause.index(h["char"]))
            if not hits:
                continue
            out.append(
                {
                    "key": f"{seg_idx}:{clause_idx}",
                    "segment_idx": seg_idx,
                    "clause_idx": clause_idx,
                    "clause": clause,
                    "hard_chars": hits,
                }
            )
    return out


def split_trailing_punct(clause: str) -> tuple[str, str]:
    m = re.match(r"^(.*?)([，；：、。！？!?,.;:…”’」』）)\]]*)$", clause)
    if not m:
        return clause, ""
    return m.group(1), m.group(2)


def make_cloze(segment: str) -> tuple[list, list[dict]]:
    clauses = split_clauses(segment)
    if len(clauses) == 1:
        core, punct = split_trailing_punct(clauses[0])
        if not core:
            return [clauses[0]], []
        parts = [0] + ([punct] if punct else [])
        return parts, [{"answers": [core], "length": max(1, len(normalize_answer(core)))}]
    k = 1 if len(clauses) <= 3 else 2
    max_blanks = min(k, len(clauses) - 1)
    seed = int(hashlib.md5(segment.encode("utf-8")).hexdigest()[:8], 16)
    start = seed % len(clauses)
    order_idx = [(start + i) % len(clauses) for i in range(len(clauses))]
    chosen = set(order_idx[:max_blanks])
    parts: list = []
    blanks: list[dict] = []
    blank_no: dict[int, int] = {}
    for i, clause in enumerate(clauses):
        if i in chosen:
            core, punct = split_trailing_punct(clause)
            if not core:
                parts.append(clause)
                continue
            blank_no[i] = len(blanks)
            blanks.append({"answers": [core], "length": max(1, len(normalize_answer(core)))})
            parts.append(blank_no[i])
            if punct:
                parts.append(punct)
        else:
            parts.append(clause)
    return parts, blanks


def note_hint(ann: dict) -> str:
    parts = []
    pin = str(ann.get("pinyin") or "").strip()
    if pin:
        parts.append(f"读音：{pin}")
    ans = str(ann.get("answer") or "").strip()
    if ans:
        parts.append(f"释义共 {len(ans)} 字，开头为「{ans[0]}」")
    return "；".join(parts)


def make_question(cand: dict, ctx: dict) -> dict:
    item = cand["item"]
    content = item["content"]
    ctype = cand["ctype"]
    key = cand["key"]
    mode = ctx["mode"]
    rng: random.Random = ctx["rng"]
    display_mode = ctype if mode == "hard" and ctype in ("fill", "char") else mode
    base = {
        "id": f"q{cand['pos']}",
        "mode": display_mode,
        "card_type": ctype,
        "card_key": key,
        "item_id": item["id"],
        "item_title": item["title"],
        "item_kind": item["kind"],
        "item_category": item.get("category", ""),
        "item_meta": " · ".join(
            [x for x in (item.get("author", ""), item.get("dynasty", ""), item.get("category", "")) if x]
        ) or (item.get("category") or "自定义"),
    }
    if ctype == "cloze":
        idx = int(key)
        segments = content.get("segments") or []
        seg = segments[idx]
        parts, blanks = make_cloze(seg)
        prev = segments[idx - 1] if idx > 0 else ""
        base.update(
            {
                "context": prev,
                "parts": parts,
                "blanks": blanks,
                "full": seg,
                "first_hint": seg[:2],
                "meaning_hint": cloze_hint(item, idx, seg),
                "position": idx + 1,
                "segment_total": len(segments),
            }
        )
        return base
    if ctype == "fill":
        fd = cand["payload"]
        segments = content.get("segments") or []
        seg_idx = fd["segment_idx"]
        ci = fd["clause_idx"]
        all_clauses: list[str] = []
        target_global = 0
        for si, seg_text in enumerate(segments):
            cl = split_clauses(seg_text)
            if si == seg_idx:
                target_global = len(all_clauses) + ci
            all_clauses.extend(cl)
        target = all_clauses[target_global]
        # 上下句各放宽到 2–3 句，让上下文同时帮助回忆整段背诵内容。
        context_n = rng.randint(2, 3)
        before_lines = all_clauses[max(0, target_global - context_n):target_global]
        after_lines = all_clauses[target_global + 1:target_global + 1 + context_n]
        clauses = split_clauses(segments[seg_idx])
        base.update(
            {
                "before": "".join(before_lines),
                "after": "".join(after_lines),
                "before_lines": before_lines,
                "after_lines": after_lines,
                "target": target,
                "answer": target.rstrip("，；：、。！？") or target,
                "seg_before": "".join(clauses[:ci]),
                "seg_after": "".join(clauses[ci + 1:]),
                "full": segments[seg_idx],
                "hard_chars": [
                    {"char": h["char"], "pinyin": h.get("pinyin", ""), "meaning": h.get("meaning", "")}
                    for h in fd["hard_chars"]
                ],
                "position": seg_idx + 1,
                "segment_total": len(segments),
                "context_size": context_n,
            }
        )
        return base
    if ctype == "prompt":
        idx = int(key)
        prompt = (content.get("prompts") or [])[idx]
        blanks = []
        for alts in prompt.get("answers") or []:
            alts = [str(a) for a in (alts if isinstance(alts, list) else [alts]) if str(a).strip()]
            blanks.append(
                {
                    "answers": alts,
                    "length": max(1, max((len(normalize_answer(a)) for a in alts), default=1)),
                }
            )
        base.update(
            {
                "prompt": prompt.get("q", ""),
                "blanks": blanks,
                "tip": prompt.get("tip", ""),
                "position": idx + 1,
                "prompt_total": len(content.get("prompts") or []),
            }
        )
        return base
    if ctype == "char":
        hc = cand["payload"]
        ch = hc["char"]
        context = ""
        for seg in content.get("segments") or []:
            if ch in seg:
                context = seg.replace(ch, "＿")
                break
        if not context:
            context = "".join(content.get("text") or []).replace(ch, "＿")[:60]
        base.update(
            {
                "char": ch,
                "pinyin": hc.get("pinyin", ""),
                "meaning": hc.get("meaning", ""),
                "context": context,
                "answer": ch,
            }
        )
        return base
    if ctype == "note":
        ann = cand["payload"]
        sentence = str(ann.get("sentence") or "")
        term = str(ann.get("term") or "")
        ts = max(0, min(int(ann.get("term_start") or 0), len(sentence)))
        te = max(ts, min(int(ann.get("term_end") or (ts + len(term))), len(sentence)))
        annotations = content.get("annotations") or []
        idx = int(key)
        base.update(
            {
                "sentence": sentence,
                "before": sentence[:ts],
                "term": term,
                "after": sentence[te:],
                "pinyin": str(ann.get("pinyin") or ""),
                "answer": str(ann.get("answer") or ""),
                "hint": note_hint(ann),
                "position": idx + 1,
                "note_total": len(annotations),
            }
        )
        return base
    if ctype == "word" and mode == "word_en":
        w = content
        pool = []
        seen = {w.get("meaning", "")}
        for other in ctx["all_items"]:
            if other["kind"] != "word" or other["id"] == item["id"]:
                continue
            m = other["content"].get("meaning", "")
            if m and m not in seen:
                seen.add(m)
                pool.append(m)
        rng.shuffle(pool)
        options = [w.get("meaning", "")] + pool[:3]
        rng.shuffle(options)
        base.update(
            {
                "word": w.get("word") or item["title"],
                "phonetic": w.get("phonetic", ""),
                "pos": w.get("pos", ""),
                "options": options,
                "answer": w.get("meaning", ""),
                "example": w.get("example", ""),
                "exampleZh": w.get("exampleZh", ""),
            }
        )
        return base
    if ctype == "word" and mode == "word_zh":
        w = content
        variants = word_variants(w.get("word") or item["title"])
        base.update(
            {
                "prompt": f"{w.get('pos', '')} {w.get('meaning', '')}".strip(),
                "blanks": [{"answers": variants, "length": max(1, len(w.get("word") or item["title"]))}],
                "word": w.get("word") or item["title"],
                "phonetic": w.get("phonetic", ""),
                "pos": w.get("pos", ""),
                "meaning": w.get("meaning", ""),
                "example": w.get("example", ""),
                "exampleZh": w.get("exampleZh", ""),
            }
        )
        return base
    raise APIError(400, "无法生成题目")


def build_session(conn: sqlite3.Connection, deck: dict, mode: str, item_id: str | None, scope: str, count: int, shuffle: bool) -> dict:
    if mode not in MODE_TO_CARD:
        raise APIError(400, "未知的练习模式")
    if deck["kind"] == "word" and mode not in ("word_en", "word_zh"):
        raise APIError(400, "单词词库只能进行单词练习")
    if deck["kind"] in ("poem", "text") and mode in ("word_en", "word_zh"):
        raise APIError(400, "当前词库不是单词词库")
    if scope not in ("smart", "due", "weak", "new", "all"):
        raise APIError(400, "未知的练习范围")

    all_items = load_items(conn, deck["id"])
    target_items = all_items
    if item_id:
        target_items = [it for it in all_items if it["id"] == item_id]
        if not target_items:
            raise APIError(404, "篇目不存在")
    count = int(clamp(count, 0, 300))

    candidates = build_candidates(target_items, mode)
    cards_by_item = load_cards_by_item(conn, [it["id"] for it in target_items])
    settings = load_settings(conn)
    rng = random.Random()
    today = today_str()
    selected, available = select_candidates(
        candidates, cards_by_item, scope, count, shuffle, settings["new_limit"], today, rng
    )
    ctx = {"mode": mode, "rng": rng, "all_items": all_items}
    questions = [make_question(cand, ctx) for cand in selected]

    empty_reason = ""
    if not questions:
        if not all_items:
            empty_reason = "当前词库还没有内容，请到「数据与设置」添加。"
        elif mode == "hard":
            empty_reason = "当前词库没有可练的生僻字 / 易错字。可以先试试背诵或默写。"
        elif mode == "char":
            empty_reason = "这里没有可练的易错字。可以先试试背诵或默写。"
        elif mode == "fill":
            empty_reason = "当前词库没有含生僻字/易错字的句子，无法生成上下文填空。"
        elif mode == "note":
            empty_reason = "当前词库还没有课下注释，无法生成注释练习。"
        elif scope == "due":
            empty_reason = "目前没有到期需要复习的内容，可以试试「智能复习」或「全部内容」。"
        elif scope == "weak":
            empty_reason = "还没有标记为「忘了」或「模糊」的薄弱内容。"
        elif scope == "new":
            empty_reason = "本套内容都已经开始学习啦。"
        elif scope == "smart":
            empty_reason = "没有到期内容，也没有可用的新内容。可以调高新卡上限，或选择「全部内容」。"
        else:
            empty_reason = "暂无可练习的内容。"
    return {
        "deck": {"id": deck["id"], "name": deck["name"], "kind": deck["kind"]},
        "mode": mode,
        "scope": scope,
        "item_id": item_id,
        "total_available": available,
        "questions": questions,
        "empty_reason": empty_reason,
    }


def apply_srs(conn: sqlite3.Connection, item_id: str, ctype: str, key: str, grade: int, now: str) -> dict:
    row = conn.execute(
        "SELECT * FROM cards WHERE item_id = ? AND card_type = ? AND card_key = ?", (item_id, ctype, key)
    ).fetchone()
    if row:
        ease = float(row["ease"])
        interval = int(row["interval"])
        reps = int(row["reps"])
        lapses = int(row["lapses"])
        streak = int(row["streak"])
    else:
        ease, interval, reps, lapses, streak = 2.5, 0, 0, 0, 0
    today = date.today()
    if grade == 0:
        ease = max(1.3, ease - 0.25)
        interval = 0
        streak = 0
        lapses += 1
    elif grade == 1:
        ease = max(1.3, ease - 0.15)
        interval = 1
        streak = 0
    elif grade == 2:
        ease = clamp(ease, 1.3, 3.0)
        if reps == 0 or interval == 0:
            interval = 1
        elif interval <= 2:
            interval = 3
        else:
            interval = max(interval + 1, int(round(interval * ease)))
        interval = min(interval, 365)
        streak += 1
    else:
        ease = min(3.0, ease + 0.12)
        if reps == 0 or interval == 0:
            interval = 4
        else:
            interval = max(interval + 2, int(round(interval * ease * 1.25)))
        interval = min(interval, 365)
        streak += 1
    reps += 1
    due = (today + timedelta(days=interval)).isoformat()
    conn.execute(
        """INSERT INTO cards(item_id, card_type, card_key, ease, interval, due_date, reps, lapses, last_grade, last_review, streak)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)
           ON CONFLICT(item_id, card_type, card_key) DO UPDATE SET
             ease=excluded.ease, interval=excluded.interval, due_date=excluded.due_date,
             reps=excluded.reps, lapses=excluded.lapses, last_grade=excluded.last_grade,
             last_review=excluded.last_review, streak=excluded.streak""",
        (item_id, ctype, key, ease, interval, due, reps, lapses, grade, now, streak),
    )
    card = {
        "item_id": item_id,
        "card_type": ctype,
        "card_key": key,
        "ease": round(ease, 2),
        "interval": interval,
        "due_date": due,
        "reps": reps,
        "lapses": lapses,
        "last_grade": grade,
        "last_review": now,
        "streak": streak,
    }
    card["mastery"] = round(mastery_value(card), 2)
    return card


def validate_card_key(item: dict, ctype: str, key: str) -> None:
    valid = {(t, k) for t, k, _ in item_slots(item)}
    if (ctype, key) not in valid:
        raise APIError(400, "无效的题目标识")


# ---------------------------------------------------------------------------
# API handlers
# ---------------------------------------------------------------------------

def api_bootstrap(conn: sqlite3.Connection, query: dict) -> dict:
    today = today_str()
    deck = get_deck(conn, (query.get("deck") or [None])[0], fallback=True)
    deck_rows = conn.execute("SELECT * FROM decks ORDER BY order_no, created_at, id").fetchall()
    decks = [deck_brief(conn, dict(r), today) for r in deck_rows]
    m = deck_metrics(conn, deck, today)
    summaries = [make_item_summary(it, m["per_item"][it["id"]]) for it in m["items"]]
    summary_by_id = {s["id"]: s for s in summaries}

    recommended = None
    recent_row = conn.execute(
        "SELECT item_id FROM activity WHERE deck_id = ? ORDER BY id DESC LIMIT 1", (deck["id"],)
    ).fetchone()
    if recent_row and recent_row["item_id"] in summary_by_id:
        cand = summary_by_id[recent_row["item_id"]]
        if cand["progress"]["mastered"] < cand["progress"]["total"]:
            recommended = cand
    if recommended is None:
        in_progress = [s for s in summaries if s["progress"]["scheduled"] > 0 and s["progress"]["mastered"] < s["progress"]["total"]]
        if in_progress:
            in_progress.sort(key=lambda s: (-s["progress"]["due"], s["progress"]["percent"]))
            recommended = in_progress[0]
    if recommended is None:
        unstarted = [s for s in summaries if s["progress"]["scheduled"] == 0]
        if unstarted:
            unstarted.sort(key=lambda s: (s["progress"]["total"], s["title"]))
            recommended = unstarted[0]
    if recommended is None and summaries:
        recommended = summaries[0]

    return {
        "app": {"name": APP_NAME, "version": APP_VERSION},
        "deck": next(d for d in decks if d["id"] == deck["id"]),
        "decks": decks,
        "settings": load_settings(conn),
        "today": today_summary(conn),
        "overall": m["overall"],
        "tasks": task_list(deck, m["by_type"]),
        "activity7": activity7(conn, deck["id"]),
        "recommended": recommended,
        "recentItemId": recent_row["item_id"] if recent_row else None,
    }


def api_library(conn: sqlite3.Connection, query: dict) -> dict:
    today = today_str()
    deck = get_deck(conn, (query.get("deck") or [None])[0], fallback=False)
    q = (query.get("q") or [""])[0].strip().lower()
    category = (query.get("category") or [""])[0].strip()
    status = (query.get("status") or ["all"])[0].strip()
    m = deck_metrics(conn, deck, today)

    all_summaries = [make_item_summary(it, m["per_item"][it["id"]]) for it in m["items"]]
    categories: dict[str, int] = {}
    for s in all_summaries:
        cat = s["category"] or ("单词" if s["kind"] == "word" else "其他")
        categories[cat] = categories.get(cat, 0) + 1

    def matches_text(item: dict, summary: dict, needle: str) -> bool:
        if not needle:
            return True
        hay = [item["title"], item.get("author", ""), item.get("dynasty", ""), item.get("volume", ""), item.get("category", "")]
        content = item["content"]
        if item["kind"] == "word":
            hay += [content.get("word", ""), content.get("meaning", ""), content.get("example", "")]
        else:
            hay += content.get("text") or []
            hay += [p.get("q", "") for p in content.get("prompts") or []]
            for ann in content.get("annotations") or []:
                if isinstance(ann, dict):
                    hay += [ann.get("term", ""), ann.get("answer", "")]
        return any(needle in str(h).lower() for h in hay)

    filtered = []
    for idx, item in enumerate(m["items"]):
        s = all_summaries[idx]
        if category and (s["category"] or ("单词" if s["kind"] == "word" else "其他")) != category:
            continue
        if status == "new" and s["progress"]["scheduled"] != 0:
            continue
        if status == "learning" and not (0 < s["progress"]["scheduled"] and s["progress"]["mastered"] < s["progress"]["total"]):
            continue
        if status == "mastered" and not (s["progress"]["total"] > 0 and s["progress"]["mastered"] == s["progress"]["total"]):
            continue
        if status == "due" and s["progress"]["due"] <= 0:
            continue
        if not matches_text(item, s, q):
            continue
        filtered.append(s)

    return {
        "deck": {"id": deck["id"], "name": deck["name"], "kind": deck["kind"], "builtin": bool(deck["builtin"])},
        "categories": [{"name": k, "count": v} for k, v in categories.items()],
        "items": filtered,
        "total": len(all_summaries),
        "filtered": len(filtered),
    }


def api_item_detail(conn: sqlite3.Connection, item_id: str) -> dict:
    row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if not row:
        raise APIError(404, "篇目不存在")
    item = dict(row)
    item["content"] = json.loads(item["content"])
    deck = get_deck(conn, item["deck_id"])
    cards = load_cards_by_item(conn, [item["id"]])
    prog = item_progress(item, cards.get(item["id"], {}), today_str())
    summary = make_item_summary(item, prog)
    if item["kind"] == "word":
        return {
            "item": summary,
            "deck": {"id": deck["id"], "name": deck["name"], "kind": deck["kind"], "builtin": bool(deck["builtin"])},
            "content": item["content"],
            "progress": prog,
        }
    c = item["content"]
    return {
        "item": summary,
        "deck": {"id": deck["id"], "name": deck["name"], "kind": deck["kind"], "builtin": bool(deck["builtin"])},
        "content": {
            "text": c.get("text") or [],
            "segments": c.get("segments") or [],
            "hardChars": c.get("hardChars") or [],
            "annotations": c.get("annotations") or [],
            "annotationCount": len(c.get("annotations") or []),
            "notes": c.get("notes") or [],
            "translation": c.get("translation") or [],
            "form": c.get("form", ""),
            "theme": c.get("theme") or [],
            "emotion": c.get("emotion", ""),
            "syllabusNo": c.get("syllabusNo"),
            "syllabusGroup": c.get("syllabusGroup"),
            "since": c.get("since"),
            "source": c.get("source", ""),
            "promptCount": len(c.get("prompts") or []),
            "fillCount": len(fill_defs(item)),
            "promptsPreview": [
                {"q": p.get("q", ""), "blanks": len(p.get("answers") or []), "tip": p.get("tip", "")}
                for p in c.get("prompts") or []
            ],
        },
        "progress": prog,
    }


def api_session(conn: sqlite3.Connection, query: dict) -> dict:
    deck = get_deck(conn, (query.get("deck") or [None])[0], fallback=False)
    mode = (query.get("mode") or ["cloze"])[0]
    scope = (query.get("scope") or ["smart"])[0]
    item_id = (query.get("item") or [None])[0] or None
    try:
        count = int(query.get("count", ["15"])[0])
    except (TypeError, ValueError):
        raise APIError(400, "题量参数无效")
    shuffle = str(query.get("shuffle", ["0"])[0]).lower() in ("1", "true", "yes")
    return build_session(conn, deck, mode, item_id, scope, count, shuffle)


def api_review(conn: sqlite3.Connection, body: dict) -> dict:
    item_id = str(body.get("item_id") or "")
    ctype = str(body.get("card_type") or "")
    key = str(body.get("card_key") if body.get("card_key") is not None else "")
    row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if not row:
        raise APIError(404, "篇目不存在")
    item = dict(row)
    item["content"] = json.loads(item["content"])
    if ctype not in CARD_LABELS:
        raise APIError(400, "无效的卡片类型")
    if item["kind"] == "word" and ctype != "word":
        raise APIError(400, "无效的卡片类型")
    if item["kind"] != "word" and ctype == "word":
        raise APIError(400, "无效的卡片类型")
    validate_card_key(item, ctype, key)

    raw_correct = body.get("correct")
    if isinstance(raw_correct, bool):
        correct = 1 if raw_correct else 0
    else:
        correct = 1 if raw_correct in (1, "1", "true", "True") else 0
    raw_grade = body.get("grade")
    if raw_grade is None:
        grade = 2 if correct else 0
    else:
        try:
            grade = int(raw_grade)
        except (TypeError, ValueError):
            raise APIError(400, "评分参数无效")
        grade = int(clamp(grade, 0, 3))
    correct = 1 if grade >= 2 else 0
    mode = str(body.get("mode") or MODE_TO_CARD.get(ctype, ctype))[:32]
    try:
        duration_ms = int(clamp(float(body.get("duration_ms") or 0), 0, 3_600_000))
    except (TypeError, ValueError):
        duration_ms = 0

    now = now_iso()
    today = today_str()
    card = apply_srs(conn, item_id, ctype, key, grade, now)

    conn.execute(
        """INSERT INTO activity(ts, date, deck_id, item_id, card_type, card_key, mode, grade, correct, duration_ms)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (now, today, item["deck_id"], item_id, ctype, key, mode, grade, correct, duration_ms),
    )
    row_ci = conn.execute("SELECT * FROM checkins WHERE date = ?", (today,)).fetchone()
    dur_sec = duration_ms / 1000.0
    if row_ci:
        conn.execute(
            "UPDATE checkins SET reviews = reviews + 1, correct = correct + ?, duration_sec = duration_sec + ?, updated_at = ? WHERE date = ?",
            (correct, dur_sec, now, today),
        )
    else:
        conn.execute(
            "INSERT INTO checkins(date, reviews, correct, duration_sec, created_at, updated_at) VALUES (?,?,?,?,?,?)",
            (today, 1, correct, dur_sec, now, now),
        )
    conn.commit()
    return {"card": card, "today": today_summary(conn), "correct": bool(correct)}


def api_stats(conn: sqlite3.Connection, query: dict) -> dict:
    today_date = date.today()
    today = today_date.isoformat()
    deck = get_deck(conn, (query.get("deck") or [None])[0], fallback=True)
    settings = load_settings(conn)
    goal = settings["daily_goal"]
    m = deck_metrics(conn, deck, today)
    summaries = [make_item_summary(it, m["per_item"][it["id"]]) for it in m["items"]]

    ci_rows = conn.execute("SELECT * FROM checkins").fetchall()
    ci_by_date = {r["date"]: r for r in ci_rows}
    total_reviews = sum(int(r["reviews"]) for r in ci_rows)
    total_correct = sum(int(r["correct"]) for r in ci_rows)
    total_sec = sum(float(r["duration_sec"] or 0) for r in ci_rows)
    days_studied = sum(1 for r in ci_rows if int(r["reviews"]) > 0)
    current_streak, longest_streak = streak_info(conn)

    # 17-week heatmap, aligned to Monday-start weeks; includes the rest of this week as future cells.
    week_start = today_date - timedelta(days=today_date.weekday()) - timedelta(weeks=16)
    heatmap = []
    for offset in range(17 * 7):
        d = week_start + timedelta(days=offset)
        r = ci_by_date.get(d.isoformat())
        count = int(r["reviews"]) if r else 0
        future = d > today_date
        if future or count <= 0:
            level = 0
        else:
            ratio = count / goal if goal > 0 else 1
            if ratio < 0.5:
                level = 1
            elif ratio < 1:
                level = 2
            elif ratio < 1.5:
                level = 3
            else:
                level = 4
        heatmap.append(
            {
                "date": d.isoformat(),
                "count": count,
                "level": level,
                "future": future,
                "is_today": d == today_date,
                "weekday": WEEKDAYS[d.weekday()],
            }
        )

    daily14 = []
    for offset in range(13, -1, -1):
        d = today_date - timedelta(days=offset)
        r = ci_by_date.get(d.isoformat())
        count = int(r["reviews"]) if r else 0
        daily14.append(
            {
                "date": d.isoformat(),
                "short": f"{d.month}/{d.day}",
                "weekday": WEEKDAYS[d.weekday()],
                "count": count,
                "goal_met": count >= goal,
                "is_today": d == today_date,
            }
        )

    categories: dict[str, dict] = {}
    for s in summaries:
        cat = s["category"] or "其他"
        c = categories.setdefault(cat, {"category": cat, "total": 0, "mastered": 0, "due": 0, "new": 0, "scheduled": 0})
        c["total"] += s["progress"]["total"]
        c["mastered"] += s["progress"]["mastered"]
        c["due"] += s["progress"]["due"]
        c["new"] += s["progress"]["new"]
        c["scheduled"] += s["progress"]["scheduled"]
    cat_list = []
    for c in categories.values():
        if c["total"] == 0:
            pct = 0
        elif c["mastered"] == c["total"]:
            pct = 100
        else:
            pct = min(99, int(round(100 * c["mastered"] / c["total"])))
        c["percent"] = pct
        cat_list.append(c)
    if deck["kind"] != "word":
        order = ["必修文言", "选必文言", "诗词曲", "自定义文本"]
        cat_list.sort(key=lambda c: (order.index(c["category"]) if c["category"] in order else 99, c["category"]))

    weak_items = sorted(
        [s for s in summaries if s["progress"]["mastered"] < s["progress"]["total"]],
        key=lambda s: (s["progress"]["percent"], -s["progress"]["due"], s["progress"]["mastered"]),
    )[:6]
    weak_items = [make_weak_card(s) for s in weak_items]

    return {
        "deck": {"id": deck["id"], "name": deck["name"], "kind": deck["kind"]},
        "totals": {
            "reviews": total_reviews,
            "correct": total_correct,
            "accuracy": int(round(100 * total_correct / total_reviews)) if total_reviews else 0,
            "days": days_studied,
            "streak": current_streak,
            "longest_streak": longest_streak,
            "minutes": round(total_sec / 60.0, 1),
            "goal": goal,
        },
        "overall": m["overall"],
        "tasks": task_list(deck, m["by_type"]),
        "heatmap": heatmap,
        "daily14": daily14,
        "categories": cat_list,
        "weakItems": weak_items,
    }


def make_weak_card(s: dict) -> dict:
    return {
        "id": s["id"],
        "title": s["title"],
        "author": s["author"],
        "category": s["category"],
        "progress": s["progress"],
    }


def api_export(conn: sqlite3.Connection) -> dict:
    decks = [dict(r) for r in conn.execute("SELECT * FROM decks ORDER BY order_no, created_at, id").fetchall()]
    items = []
    for r in conn.execute("SELECT * FROM items ORDER BY deck_id, order_no, id").fetchall():
        d = dict(r)
        d["content"] = json.loads(d["content"])
        items.append(d)
    cards = [dict(r) for r in conn.execute("SELECT * FROM cards ORDER BY item_id, card_type, card_key").fetchall()]
    checkins = [dict(r) for r in conn.execute("SELECT * FROM checkins ORDER BY date").fetchall()]
    activity = [dict(r) for r in conn.execute("SELECT * FROM activity ORDER BY id").fetchall()]
    settings = {}
    for r in conn.execute("SELECT * FROM settings").fetchall():
        try:
            settings[r["key"]] = json.loads(r["value"])
        except (TypeError, ValueError):
            settings[r["key"]] = r["value"]
    return {
        "version": 1,
        "app": APP_NAME,
        "exported_at": now_iso(),
        "decks": decks,
        "items": items,
        "cards": cards,
        "checkins": checkins,
        "activity": activity,
        "settings": settings,
    }


def api_import(conn: sqlite3.Connection, body: dict) -> dict:
    if not isinstance(body, dict) or body.get("version") != 1:
        raise APIError(400, "备份文件格式不正确（需要 version: 1）")
    decks = body.get("decks")
    items = body.get("items")
    if not isinstance(decks, list) or not isinstance(items, list) or not decks:
        raise APIError(400, "备份文件缺少词库或内容")
    cards = body.get("cards") if isinstance(body.get("cards"), list) else []
    checkins = body.get("checkins") if isinstance(body.get("checkins"), list) else []
    activity = body.get("activity") if isinstance(body.get("activity"), list) else []
    settings = body.get("settings") if isinstance(body.get("settings"), dict) else {}
    now = now_iso()
    try:
        conn.execute("BEGIN IMMEDIATE")
        for table in ("activity", "checkins", "cards", "items", "decks", "settings"):
            conn.execute(f"DELETE FROM {table}")
        for d in decks:
            conn.execute(
                "INSERT INTO decks(id, name, kind, description, builtin, order_no, created_at) VALUES (?,?,?,?,?,?,?)",
                (
                    str(d["id"]), str(d["name"]), str(d["kind"]), str(d.get("description") or ""),
                    1 if d.get("builtin") else 0, int(d.get("order_no") or 0), str(d.get("created_at") or now),
                ),
            )
        for it in items:
            content = it.get("content")
            if not isinstance(content, (dict, list)):
                raise APIError(400, "备份文件中的内容格式不正确")
            conn.execute(
                """INSERT INTO items(id, deck_id, kind, order_no, title, author, dynasty, category, volume,
                                     syllabus, difficulty, content, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    str(it["id"]), str(it["deck_id"]), str(it["kind"]), int(it.get("order_no") or 0),
                    str(it["title"]), str(it.get("author") or ""), str(it.get("dynasty") or ""),
                    str(it.get("category") or ""), str(it.get("volume") or ""), 1 if it.get("syllabus") else 0,
                    float(it.get("difficulty") or 3), json.dumps(content, ensure_ascii=False, separators=(",", ":")),
                    str(it.get("created_at") or now),
                ),
            )
        for c in cards:
            conn.execute(
                """INSERT INTO cards(item_id, card_type, card_key, ease, interval, due_date, reps, lapses, last_grade, last_review, streak)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    str(c["item_id"]), str(c["card_type"]), str(c["card_key"]), float(c.get("ease") or 2.5),
                    int(c.get("interval") or 0), str(c.get("due_date") or today_str()), int(c.get("reps") or 0),
                    int(c.get("lapses") or 0), c.get("last_grade"), c.get("last_review"), int(c.get("streak") or 0),
                ),
            )
        for c in checkins:
            conn.execute(
                "INSERT INTO checkins(date, reviews, correct, duration_sec, created_at, updated_at) VALUES (?,?,?,?,?,?)",
                (
                    str(c["date"]), int(c.get("reviews") or 0), int(c.get("correct") or 0),
                    float(c.get("duration_sec") or 0), c.get("created_at"), c.get("updated_at"),
                ),
            )
        for a in activity:
            conn.execute(
                """INSERT INTO activity(ts, date, deck_id, item_id, card_type, card_key, mode, grade, correct, duration_ms)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (
                    str(a.get("ts") or now), str(a.get("date") or today_str()), str(a["deck_id"]), str(a["item_id"]),
                    str(a["card_type"]), str(a["card_key"]), str(a.get("mode") or ""), int(a.get("grade") or 0),
                    int(a.get("correct") or 0), int(a.get("duration_ms") or 0),
                ),
            )
        merged_settings = dict(DEFAULT_SETTINGS)
        merged_settings.update({k: v for k, v in settings.items() if k in DEFAULT_SETTINGS})
        for k, v in merged_settings.items():
            conn.execute("INSERT INTO settings(key, value) VALUES (?, ?)", (k, json.dumps(v)))
        conn.commit()
    except APIError:
        conn.rollback()
        raise
    except (sqlite3.Error, KeyError, TypeError, ValueError) as exc:
        conn.rollback()
        raise APIError(400, f"导入失败：{exc}")
    return {"ok": True}


def api_create_deck(conn: sqlite3.Connection, body: dict) -> dict:
    name = str(body.get("name") or "").strip()
    kind = str(body.get("kind") or "").strip()
    description = str(body.get("description") or "").strip()[:200]
    if not name or len(name) > 30:
        raise APIError(400, "词库名称需为 1–30 个字")
    if kind not in ("text", "word"):
        raise APIError(400, "词库类型只能是文本或单词")
    if conn.execute("SELECT 1 FROM decks WHERE name = ?", (name,)).fetchone():
        raise APIError(409, "已有同名词库")
    deck_id = "custom-" + secrets.token_hex(4)
    max_order = conn.execute("SELECT COALESCE(MAX(order_no), 0) FROM decks").fetchone()[0]
    conn.execute(
        "INSERT INTO decks(id, name, kind, description, builtin, order_no, created_at) VALUES (?,?,?,?,?,?,?)",
        (deck_id, name, kind, description or ("自定义背诵文本" if kind == "text" else "自定义单词/概念"), 0, int(max_order) + 1, now_iso()),
    )
    conn.commit()
    return {"ok": True, "deck": dict(conn.execute("SELECT * FROM decks WHERE id = ?", (deck_id,)).fetchone())}


def api_delete_deck(conn: sqlite3.Connection, deck_id: str) -> dict:
    deck = get_deck(conn, deck_id)
    if deck.get("builtin"):
        raise APIError(403, "内置词库不能删除")
    conn.execute("DELETE FROM activity WHERE deck_id = ?", (deck_id,))
    conn.execute("DELETE FROM cards WHERE item_id IN (SELECT id FROM items WHERE deck_id = ?)", (deck_id,))
    conn.execute("DELETE FROM items WHERE deck_id = ?", (deck_id,))
    conn.execute("DELETE FROM decks WHERE id = ?", (deck_id,))
    conn.commit()
    return {"ok": True}


def api_add_items(conn: sqlite3.Connection, body: dict) -> dict:
    deck_id = str(body.get("deck_id") or "")
    deck = get_deck(conn, deck_id)
    now = now_iso()
    max_order = conn.execute("SELECT COALESCE(MAX(order_no), 0) FROM items WHERE deck_id = ?", (deck_id,)).fetchone()[0]
    created: list[dict] = []

    if deck["kind"] == "word":
        raw_words = body.get("words")
        if raw_words is None and body.get("word"):
            raw_words = [{"word": body.get("word"), "meaning": body.get("meaning"), "example": body.get("example", ""),
                          "phonetic": body.get("phonetic", ""), "pos": body.get("pos", "")}]
        if not isinstance(raw_words, list) or not raw_words:
            raise APIError(400, "请至少填写一个单词和释义")
        if len(raw_words) > 500:
            raise APIError(400, "一次最多导入 500 个单词")
        seen = set()
        next_order = int(max_order)
        for raw in raw_words:
            if not isinstance(raw, dict):
                raise APIError(400, "单词数据格式不正确")
            word = str(raw.get("word") or "").strip()
            meaning = str(raw.get("meaning") or "").strip()
            if not word or not meaning:
                raise APIError(400, "每个单词都需要填写「单词」和「释义」")
            if len(word) > 80 or len(meaning) > 200:
                raise APIError(400, "单词或释义过长")
            if word.lower() in seen:
                continue
            seen.add(word.lower())
            entry = {
                "word": word,
                "phonetic": str(raw.get("phonetic") or "").strip()[:80],
                "pos": str(raw.get("pos") or "").strip()[:20],
                "meaning": meaning,
                "example": str(raw.get("example") or "").strip()[:300],
                "exampleZh": str(raw.get("exampleZh") or "").strip()[:300],
            }
            next_order += 1
            item_id = "custom-" + secrets.token_hex(5)
            conn.execute(
                """INSERT INTO items(id, deck_id, kind, order_no, title, author, dynasty, category, volume,
                                     syllabus, difficulty, content, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (item_id, deck_id, "word", next_order, word, "", "", "自定义词汇", "", 0, 2.0,
                 json.dumps(entry, ensure_ascii=False, separators=(",", ":")), now),
            )
            created.append({"id": item_id, "title": word})
    else:
        title = str(body.get("title") or "").strip()
        raw_text = str(body.get("content") or "").strip()
        author = str(body.get("author") or "").strip()[:40]
        dynasty = str(body.get("dynasty") or "").strip()[:20]
        volume = str(body.get("volume") or "").strip()[:30]
        if not title or len(title) > 50:
            raise APIError(400, "标题需为 1–50 个字")
        if not raw_text:
            raise APIError(400, "请填写要背诵的内容")
        if len(raw_text) > 30000:
            raise APIError(400, "内容过长（最多 30000 字）")
        paragraphs = [re.sub(r"\s+", " ", line).strip() for line in re.split(r"\r?\n", raw_text) if line.strip()]
        segments = split_segments(paragraphs)
        joined = "".join(paragraphs)
        content = {
            "text": paragraphs,
            "segments": segments,
            "hardChars": custom_hard_chars(joined, load_hard_pool()),
            "prompts": auto_prompts(title, segments),
            "annotations": [],
            "translation": [],
            "form": "自定义",
            "theme": [],
            "emotion": "",
            "source": "custom",
        }
        next_order = int(max_order) + 1
        item_id = "custom-" + secrets.token_hex(5)
        conn.execute(
            """INSERT INTO items(id, deck_id, kind, order_no, title, author, dynasty, category, volume,
                                 syllabus, difficulty, content, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (item_id, deck_id, "text", next_order, title, author or "自定义", dynasty, "自定义文本", volume, 0, 3.0,
             json.dumps(content, ensure_ascii=False, separators=(",", ":")), now),
        )
        created.append({"id": item_id, "title": title, "segments": len(segments)})
    conn.commit()
    return {"ok": True, "created": created}


def api_update_item(conn: sqlite3.Connection, item_id: str, body: dict) -> dict:
    row = conn.execute(
        "SELECT i.*, d.builtin AS deck_builtin FROM items i JOIN decks d ON d.id = i.deck_id WHERE i.id = ?",
        (item_id,),
    ).fetchone()
    if not row:
        raise APIError(404, "内容不存在")
    item = dict(row)
    content = json.loads(item["content"])
    if item["kind"] == "word":
        word = str(body.get("word", content.get("word") or item["title"]) or "").strip()
        meaning = str(body.get("meaning", content.get("meaning") or "") or "").strip()
        if not word or not meaning:
            raise APIError(400, "单词和释义不能为空")
        if len(word) > 80 or len(meaning) > 200:
            raise APIError(400, "单词或释义过长")
        new_content = dict(content)
        new_content.update(
            {
                "word": word,
                "phonetic": str(body.get("phonetic", content.get("phonetic") or "") or "").strip()[:80],
                "pos": str(body.get("pos", content.get("pos") or "") or "").strip()[:20],
                "meaning": meaning,
                "example": str(body.get("example", content.get("example") or "") or "").strip()[:300],
                "exampleZh": str(body.get("exampleZh", content.get("exampleZh") or "") or "").strip()[:300],
            }
        )
        conn.execute(
            "UPDATE items SET title = ?, content = ? WHERE id = ?",
            (word, json.dumps(new_content, ensure_ascii=False, separators=(",", ":")), item_id),
        )
        conn.commit()
        return {"ok": True, "id": item_id}

    title = str(body.get("title", item["title"]) or "").strip()
    if not title or len(title) > 50:
        raise APIError(400, "标题需为 1–50 个字")
    raw_text = str(body.get("content", "\n".join(content.get("text") or [])) or "").strip()
    if not raw_text:
        raise APIError(400, "请填写要背诵的内容")
    if len(raw_text) > 30000:
        raise APIError(400, "内容过长（最多 30000 字）")
    author = str(body.get("author", item.get("author") or "") or "").strip()[:40]
    dynasty = str(body.get("dynasty", item.get("dynasty") or "") or "").strip()[:20]
    volume = str(body.get("volume", item.get("volume") or "") or "").strip()[:30]

    paragraphs = [re.sub(r"\s+", " ", line).strip() for line in re.split(r"\r?\n", raw_text) if line.strip()]
    segments = split_segments(paragraphs)
    joined = "".join(paragraphs)
    old_segments = content.get("segments") or []
    old_prompts = content.get("prompts") or []
    old_joined = "".join(content.get("text") or [])

    new_content = dict(content)
    new_content["text"] = paragraphs
    new_content["segments"] = segments
    new_content["hardChars"] = custom_hard_chars(joined, load_hard_pool())
    new_content["annotations"] = [] if joined != old_joined else (content.get("annotations") or [])
    old_title = item["title"]
    if segments == old_segments and title == old_title:
        new_prompts = old_prompts
    elif not old_prompts or content.get("source") == "custom":
        new_prompts = auto_prompts(title, segments)
    else:
        new_prompts = filter_valid_prompts(old_prompts, joined)
        if not new_prompts:
            new_prompts = auto_prompts(title, segments)
    new_content["prompts"] = new_prompts

    old_item = dict(item)
    old_item["content"] = content
    new_item = dict(item)
    new_item["content"] = new_content
    if segments != old_segments:
        if len(old_segments) != len(segments):
            conn.execute(
                "DELETE FROM cards WHERE item_id = ? AND card_type = 'cloze'", (item_id,)
            )
        old_fill_keys = {d["key"] for d in fill_defs(old_item)}
        new_fill_keys = {d["key"] for d in fill_defs(new_item)}
        if old_fill_keys != new_fill_keys:
            conn.execute("DELETE FROM cards WHERE item_id = ? AND card_type = 'fill'", (item_id,))
    if new_prompts != old_prompts:
        conn.execute("DELETE FROM cards WHERE item_id = ? AND card_type = 'prompt'", (item_id,))
    if new_content["annotations"] != (content.get("annotations") or []):
        conn.execute("DELETE FROM cards WHERE item_id = ? AND card_type = 'note'", (item_id,))
    valid_chars = {h["char"] for h in new_content["hardChars"]}
    for r in conn.execute(
        "SELECT card_key FROM cards WHERE item_id = ? AND card_type = 'char'", (item_id,)
    ).fetchall():
        if r["card_key"] not in valid_chars:
            conn.execute(
                "DELETE FROM cards WHERE item_id = ? AND card_type = 'char' AND card_key = ?",
                (item_id, r["card_key"]),
            )

    conn.execute(
        "UPDATE items SET title = ?, author = ?, dynasty = ?, volume = ?, content = ? WHERE id = ?",
        (title, author, dynasty, volume, json.dumps(new_content, ensure_ascii=False, separators=(",", ":")), item_id),
    )
    conn.commit()
    return {
        "ok": True,
        "id": item_id,
        "segments": len(segments),
        "prompts": len(new_prompts),
        "hardChars": len(new_content["hardChars"]),
    }


def api_delete_item(conn: sqlite3.Connection, item_id: str) -> dict:
    row = conn.execute("SELECT i.*, d.builtin AS deck_builtin FROM items i JOIN decks d ON d.id = i.deck_id WHERE i.id = ?", (item_id,)).fetchone()
    if not row:
        raise APIError(404, "内容不存在")
    conn.execute("DELETE FROM activity WHERE item_id = ?", (item_id,))
    conn.execute("DELETE FROM cards WHERE item_id = ?", (item_id,))
    conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
    conn.commit()
    return {"ok": True}


def api_update_settings(conn: sqlite3.Connection, body: dict) -> dict:
    current = load_settings(conn)
    if "daily_goal" in body:
        try:
            current["daily_goal"] = int(clamp(float(body["daily_goal"]), 1, 500))
        except (TypeError, ValueError):
            raise APIError(400, "每日目标必须是数字")
    if "new_limit" in body:
        try:
            current["new_limit"] = int(clamp(float(body["new_limit"]), 0, 100))
        except (TypeError, ValueError):
            raise APIError(400, "新卡上限必须是数字")
    for k in DEFAULT_SETTINGS:
        conn.execute(
            "INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (k, json.dumps(current[k])),
        )
    conn.commit()
    return {"ok": True, "settings": current}


def api_reset(conn: sqlite3.Connection, body: dict) -> dict:
    if str(body.get("scope") or "all") != "all":
        raise APIError(400, "目前只支持清空全部学习记录")
    conn.execute("DELETE FROM activity")
    conn.execute("DELETE FROM checkins")
    conn.execute("DELETE FROM cards")
    conn.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# HTTP server
# ---------------------------------------------------------------------------

class AppHandler(BaseHTTPRequestHandler):
    server_version = f"{APP_NAME}/{APP_VERSION}"
    db_path: Path = DEFAULT_DB
    verbose = False

    def log_message(self, fmt, *args):  # noqa: A003
        if self.verbose:
            super().log_message(fmt, *args)

    def _send_json(self, payload: dict, status: int = 200) -> None:
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        try:
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def _send_static(self, rel: str) -> None:
        if rel in ("", "/"):
            rel = "index.html"
        rel = rel.lstrip("/")
        if rel.startswith("static/"):
            rel = rel[len("static/"):]
        target = (WEB_DIR / rel).resolve()
        try:
            target.relative_to(WEB_DIR.resolve())
        except ValueError:
            self.send_error(403)
            return
        if not target.is_file():
            self.send_error(404)
            return
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        raw = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        try:
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def _read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise APIError(400, "请求体长度无效")
        if length <= 0:
            return {}
        if length > 25 * 1024 * 1024:
            raise APIError(413, "请求内容过大")
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise APIError(400, "请求体不是合法的 JSON")
        if not isinstance(data, dict):
            raise APIError(400, "请求体必须是 JSON 对象")
        return data

    def _dispatch(self, method: str) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        query = parse_qs(parsed.query)
        if not path.startswith("/api/"):
            if method == "GET":
                self._send_static(path)
            else:
                self.send_error(405)
            return
        conn = open_db(self.db_path)
        try:
            result: dict
            if method == "GET":
                if path == "/api/bootstrap":
                    result = api_bootstrap(conn, query)
                elif path == "/api/library":
                    result = api_library(conn, query)
                elif path == "/api/session":
                    result = api_session(conn, query)
                elif path == "/api/stats":
                    result = api_stats(conn, query)
                elif path == "/api/export":
                    result = api_export(conn)
                elif path == "/api/settings":
                    result = {"settings": load_settings(conn)}
                elif path.startswith("/api/items/"):
                    result = api_item_detail(conn, path[len("/api/items/"):])
                elif path == "/api/items":
                    deck = get_deck(conn, (query.get("deck") or [None])[0], fallback=True)
                    result = api_library(conn, query)
                else:
                    raise APIError(404, "接口不存在")
            elif method == "POST":
                body = self._read_json()
                if path == "/api/review":
                    result = api_review(conn, body)
                elif path == "/api/decks":
                    result = api_create_deck(conn, body)
                elif path == "/api/items":
                    result = api_add_items(conn, body)
                elif path == "/api/import":
                    result = api_import(conn, body)
                elif path == "/api/reset":
                    result = api_reset(conn, body)
                elif path.startswith("/api/decks/") and path.endswith("/delete"):
                    result = api_delete_deck(conn, path[len("/api/decks/"):-len("/delete")])
                elif path.startswith("/api/items/") and path.endswith("/delete"):
                    result = api_delete_item(conn, path[len("/api/items/"):-len("/delete")])
                else:
                    raise APIError(404, "接口不存在")
            elif method == "PUT":
                body = self._read_json()
                if path == "/api/settings":
                    result = api_update_settings(conn, body)
                elif path.startswith("/api/items/"):
                    result = api_update_item(conn, path[len("/api/items/"):], body)
                else:
                    raise APIError(404, "接口不存在")
            else:
                raise APIError(405, "不支持的请求方法")
            self._send_json(result)
        except APIError as exc:
            self._send_json({"error": exc.message}, exc.status)
        except Exception as exc:  # pragma: no cover - defensive
            traceback.print_exc()
            self._send_json({"error": f"服务器内部错误：{exc}"}, 500)
        finally:
            conn.close()

    def do_GET(self):  # noqa: N802
        self._dispatch("GET")

    def do_POST(self):  # noqa: N802
        self._dispatch("POST")

    def do_PUT(self):  # noqa: N802
        self._dispatch("PUT")

    def do_DELETE(self):  # noqa: N802
        self._dispatch("DELETE")


def find_free_port(host: str, preferred: int) -> int:
    import socket

    for port in range(preferred, preferred + 30):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind((host, port))
                return port
            except OSError:
                continue
    raise SystemExit(f"无法在 {preferred}–{preferred + 29} 找到空闲端口")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Recitilo 记诵 —— 本地背书与默写辅助")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--db", default=str(DEFAULT_DB))
    parser.add_argument("--open", action="store_true", help="启动后自动打开浏览器")
    parser.add_argument("--no-open", action="store_true", help="不自动打开浏览器")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)

    db_path = Path(args.db).resolve()
    init_db(db_path)
    AppHandler.db_path = db_path
    AppHandler.verbose = args.verbose
    port = find_free_port(args.host, args.port)
    server = ThreadingHTTPServer((args.host, port), AppHandler)
    server.daemon_threads = True
    url = f"http://{args.host}:{port}/"
    print("┌──────────────────────────────────────────────┐")
    print("│  Recitilo · 记诵                             │")
    print("│  本地背书 · 默写 · 易错字 · 单词             │")
    print("└──────────────────────────────────────────────┘")
    print(f"  打开浏览器访问：{url}")
    print(f"  数据文件：{db_path}")
    print("  按 Ctrl+C 结束程序。")
    if args.open and not args.no_open:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。学习记录已保存在本地。")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
