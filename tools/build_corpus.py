#!/usr/bin/env python3
"""Build data/corpus.json from the open chinese-language-k12 dataset.

Usage:
    python tools/build_corpus.py --source C:/path/to/chinese-language-k12

The source repository is only needed when regenerating the bundled corpus.
Original classical texts are public domain; notes/translations from the source
repository are CC BY 4.0 (see README.md).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
DATA = ROOT / "data"

GROUP_LABELS = {
    "必修": "必修文言",
    "选择性必修": "选必文言",
    "选修": "选修文言",
    "诗词曲": "诗词曲",
}
CATEGORY_ORDER = ["必修文言", "选必文言", "选修文言", "诗词曲", "教材拓展"]

# Two pieces on the 72-piece list live under primary/junior folders in the
# source repository; they are pulled back into the high-school deck here.
EXTRA_SYLLABUS = {
    "shanjuqiuming": {"gaokaoNo": 9, "gaokaoGroup": "诗词曲", "gaokaoSince": 2023},
    "chaotianzi": {"gaokaoNo": 40, "gaokaoGroup": "诗词曲", "gaokaoSince": 2023},
}

# 2027 届广东高考背诵范围：选修 12 篇中仅保留《老子》八章、《大学》、《兰亭集序》；
# 教材拓展仅保留《游园》。其余篇目不再进入内置古诗文库。
EXCLUDED_IDS = {
    # 选修文言 12 篇中不要求背诵的 9 篇
    "jishi-jiangfanjueyu",
    "zhongyong",
    "mengziyize",
    "xiaoyaoyou",
    "jianzhukeshu",
    "tengwanggexu",
    "huanggangzhulouji",
    "shangshumihan",
    "gudaishilun",
    # 教材拓展 13 篇中不保留的 12 篇（保留 youyuan）
    "chayangge",
    "fuyi",
    "yuqishu",
    "paodingjienu",
    "zhihuwutuiqinshi",
    "hongmenyan",
    "qihuanjinwen",
    "renjieburenrenzhixin",
    "jianai",
    "kongque",
    "mang",
    "suwuzhuan",
}

META_DESCRIPTION = "统编高中古诗文 64 篇：必修文言 10 + 选必文言 10 + 选修文言 3 + 诗词曲 40 + 教材拓展 1"

# The source dataset truncates these four ci poems (its render_split metadata
# lists fewer stanzas than the actual poem). Restore the missing standard lines.
TEXT_FIXES = {
    "pusaman-wentingyun": {
        "append": ["新贴绣罗襦，双双金鹧鸪。"],
    },
    "sumuzhe": {
        "append": ["五月渔郎相忆否？小楫轻舟，梦入芙蓉浦。"],
    },
    "pusaman-zaoxiang": {
        "append": ["江晚正愁余，山深闻鹧鸪。"],
    },
    "qingyu-an": {
        "insert_before_last": ["蛾儿雪柳黄金缕。笑语盈盈暗香去。"],
    },
    # 课标 only requires 【端正好】; the source also includes 【滚绣毬】.
    "changting-songbei": {
        "keep_paragraphs": [0],
    },
    "yange-xing": {
        "drop_prefix": "开元二十六年",
    },
    # 课标默写范围 is the single paragraph from 「屈平疾王听之不聪也」 to
    # 「虽与日月争光可也」; the source bundles the whole biography.
    "quyuanliezhuan": {
        "keep_containing": "屈平疾王听之不聪也",
    },
}


def apply_text_fixes(item_id: str, paragraphs: list[str]) -> list[str]:
    fix = TEXT_FIXES.get(item_id)
    if not fix:
        return paragraphs
    out = list(paragraphs)
    if "append" in fix:
        out.extend(fix["append"])
    if "insert_before_last" in fix:
        out = out[:-1] + list(fix["insert_before_last"]) + out[-1:]
    if "keep_paragraphs" in fix:
        out = [out[i] for i in fix["keep_paragraphs"] if i < len(out)]
    if "drop_prefix" in fix:
        out = [p for p in out if not p.startswith(fix["drop_prefix"])]
    if "keep_containing" in fix:
        out = [p for p in out if fix["keep_containing"] in p]
    return out


def split_long_sentence(sentence: str, limit: int = 44) -> list[str]:
    """Split an over-long prose sentence at commas/colons, keeping every char."""
    if len(sentence) <= limit:
        return [sentence]
    clauses = re.findall(r"[^，：]+[，：]?|[，：]", sentence)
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
    # Very long single clauses are left intact rather than cut mid-word.
    return chunks or [sentence]


def split_segments(paragraphs: list[str]) -> list[str]:
    segments: list[str] = []
    sentence_re = re.compile(r"[^。！？；]+[。！？；]+[”’」』）]*|[^。！？；]+$")
    for para in paragraphs:
        for sentence in sentence_re.findall(para):
            sentence = sentence.strip()
            if not sentence:
                continue
            segments.extend(split_long_sentence(sentence))
    return segments


def smart_quotes(text: str) -> str:
    """Turn ASCII quotes into Chinese curly quotes, alternating within a paragraph."""
    out: list[str] = []
    double_open = True
    single_open = True
    for ch in text:
        if ch == '"':
            out.append("“" if double_open else "”")
            double_open = not double_open
        elif ch == "'":
            out.append("‘" if single_open else "’")
            single_open = not single_open
        else:
            out.append(ch)
    return "".join(out)


def normalize_for_match(text: str) -> str:
    """Keep only CJK letters and Latin/digits for answer validation."""
    return re.sub(r"[^\u3400-\u9fff\U00020000-\U0002ffffA-Za-z0-9]", "", text)


def parse_markdown_sections(md_text: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {}
    current = None
    for raw in md_text.splitlines():
        line = raw.rstrip()
        if line.startswith("## "):
            current = line[3:].strip()
            sections.setdefault(current, [])
        elif line.startswith("# "):
            current = None
        elif current is not None:
            sections[current].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def parse_bullets(block: str) -> list[str]:
    items: list[str] = []
    for raw in block.splitlines():
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r"^[-*]\s+", "", line)
        line = re.sub(r"^\d+[.、]\s*", "", line)
        if raw.startswith((" ", "\t")) and items:
            items[-1] += line
        else:
            items.append(line)
    return [x for x in items if x]


def parse_lines(block: str) -> list[str]:
    """Parse translation sections: bullets, numbered lines, or plain paragraphs."""
    lines = [re.sub(r"^[-*]\s+", "", ln.strip()) for ln in block.splitlines() if ln.strip()]
    return [re.sub(r"^\d+[.、]\s*", "", x) for x in lines if x]


def extract_body_text(md_text: str) -> list[str]:
    """Extract poem lines between the blockquote header and the first ## section."""
    body = md_text.split("\n---\n", 1)[1] if "\n---\n" in md_text else md_text
    out = []
    for raw in body.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            break
        if not line or line.startswith("# ") or line.startswith("> "):
            continue
        out.append(line)
    return out


def load_item_source(source: Path, rec: dict) -> tuple[str, dict[str, str]]:
    md_path = source / rec["_path"]
    md = md_path.read_text(encoding="utf-8") if md_path.exists() else ""
    return md, parse_markdown_sections(md)


def category_for(rec: dict) -> str:
    if rec.get("gaokaoGroup") in GROUP_LABELS:
        return GROUP_LABELS[rec["gaokaoGroup"]]
    return "教材拓展"


def build(source: Path) -> dict:
    poems_json = json.loads((source / "data" / "poems.json").read_text(encoding="utf-8"))
    hard_pool: dict[str, dict] = json.loads((CONTENT / "hard_chars.json").read_text(encoding="utf-8"))
    prompts_by_id: dict[str, list[dict]] = json.loads((CONTENT / "prompts.json").read_text(encoding="utf-8"))
    all_records = poems_json["poems"]

    records = [r for r in all_records if r.get("stage") == "高中"]
    # Add the two 72-list poems that the source keeps in other stages.
    for wanted_id, extra in EXTRA_SYLLABUS.items():
        rec = next((r for r in all_records if r.get("id") == wanted_id), None)
        if rec is None:
            raise SystemExit(f"source dataset is missing {wanted_id}")
        cloned = dict(rec)
        cloned.update(extra)
        records.append(cloned)
    records = [r for r in records if r["id"] not in EXCLUDED_IDS]

    items = []
    for rec in records:
        md, sections = load_item_source(source, rec)
        paragraphs = [p for p in rec.get("fullLinesPunct") or [] if p.strip()]
        if not paragraphs:
            paragraphs = extract_body_text(md)
        paragraphs = apply_text_fixes(rec["id"], [smart_quotes(p.strip()) for p in paragraphs])
        paragraphs = [re.sub(r"\s+", "", p) for p in paragraphs if p.strip()]
        if not paragraphs:
            raise SystemExit(f"no full text for {rec['id']}")

        segments = split_segments(paragraphs)
        joined = "".join(paragraphs)
        if "".join(segments) != joined:
            raise SystemExit(f"segment split lost characters in {rec['id']}")

        hard_chars = []
        for ch, info in hard_pool.items():
            if ch in joined:
                hard_chars.append({"char": ch, "pinyin": info["pinyin"], "meaning": info["meaning"]})
        hard_chars.sort(key=lambda c: joined.index(c["char"]))

        raw_prompts = prompts_by_id.get(rec["id"], [])
        prompts = []
        norm_text = normalize_for_match(joined)
        for idx, p in enumerate(raw_prompts):
            answers = p.get("a") or []
            if isinstance(answers, str):
                answers = [answers]
            if not answers:
                raise SystemExit(f"prompt without answer in {rec['id']}#{idx}")
            clean_answers = []
            for ans in answers:
                if isinstance(ans, list):
                    alts = [str(x).strip() for x in ans if str(x).strip()]
                    if not alts:
                        raise SystemExit(f"empty alternative in {rec['id']}#{idx}")
                    for alt in alts:
                        if normalize_for_match(alt) not in norm_text:
                            raise SystemExit(f"answer not in text: {rec['id']}#{idx}: {alt!r}")
                    clean_answers.append(alts)
                else:
                    ans = str(ans).strip()
                    if normalize_for_match(ans) not in norm_text:
                        raise SystemExit(f"answer not in text: {rec['id']}#{idx}: {ans!r}")
                    clean_answers.append([ans])
            prompts.append(
                {
                    "q": str(p["q"]).strip(),
                    "answers": clean_answers,
                    "tip": str(p.get("tip", "")).strip(),
                }
            )

        group = rec.get("gaokaoGroup")
        no = rec.get("gaokaoNo")
        since = rec.get("gaokaoSince")
        category = category_for(rec)
        item = {
            "id": rec["id"],
            "title": rec["title"],
            "author": rec.get("author") or "佚名",
            "dynasty": rec.get("dynasty") or "",
            "volume": rec.get("volume") or "",
            "category": category,
            "form": rec.get("form") or "",
            "syllabus": bool(no and group),
            "syllabusNo": no if (no and group) else None,
            "syllabusGroup": group if (no and group) else None,
            "since": since if (no and group) else None,
            "difficulty": rec.get("difficulty") or 3,
            "examFreq": rec.get("examFreq") or 0,
            "theme": rec.get("theme") or [],
            "emotion": rec.get("emotion") or "",
            "text": paragraphs,
            "segments": segments,
            "hardChars": hard_chars,
            "prompts": prompts,
            "notes": parse_bullets(sections.get("注释", ""))[:80],
            "translation": parse_lines(sections.get("译文", ""))[:80],
            "source": "chinese-language-k12 / 丢词大作战",
        }
        items.append(item)

    order_key = lambda it: (
        CATEGORY_ORDER.index(it["category"]),
        it["syllabusNo"] if it["syllabusNo"] is not None and it["category"] != "教材拓展" else 999,
        it["volume"],
        it["title"],
    )
    items.sort(key=order_key)

    # Remove hard-char entries that do not actually occur in the corpus.
    corpus_text = "".join("".join(it["text"]) for it in items)
    used_chars = {c for c in hard_pool if c in corpus_text}
    unused = sorted(set(hard_pool) - used_chars)

    result = {
        "meta": {
            "title": "高中必背古诗文",
            "description": META_DESCRIPTION,
            "count": len(items),
            "syllabusCount": sum(1 for x in items if x["syllabus"]),
            "textLicense": "Public Domain（古诗文原文）",
            "annotationLicense": "CC BY 4.0（注释、译文），来源：chinese-language-k12 / 丢词大作战",
            "builtBy": "tools/build_corpus.py",
        },
        "hardPool": {k: v for k, v in hard_pool.items() if k in used_chars},
        "items": items,
    }
    return result, unused


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, help="Path to a checkout of diuci/chinese-language-k12")
    parser.add_argument("--out", default=str(DATA / "corpus.json"))
    args = parser.parse_args()
    result, unused = build(Path(args.source))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    total_chars = sum(len("".join(it["text"])) for it in result["items"])
    total_prompts = sum(len(it["prompts"]) for it in result["items"])
    total_chars_hard = sum(len(it["hardChars"]) for it in result["items"])
    missing_prompts = [it["id"] for it in result["items"] if not it["prompts"]]
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KB)")
    print(f"items={len(result['items'])} syllabus={result['meta']['syllabusCount']} chars={total_chars}")
    print(f"prompts={total_prompts} hardCharLinks={total_chars_hard} pool={len(result['hardPool'])}")
    if unused:
        print(f"unused hard chars ({len(unused)}): {''.join(unused)}")
    if missing_prompts:
        print(f"items without prompts ({len(missing_prompts)}): {', '.join(missing_prompts)}")


if __name__ == "__main__":
    main()
