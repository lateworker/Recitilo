"""Focused backend tests for Recitilo (stdlib unittest, temp database)."""
from __future__ import annotations

import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import server  # noqa: E402


class FixedRng:
    def __init__(self, n: int):
        self.n = n

    def randint(self, a: int, b: int) -> int:
        return self.n


def fill_question(item: dict, key: str, context_n: int = 2) -> dict:
    d = next(d for d in server.fill_defs(item) if d["key"] == key)
    cand = {"item": item, "ctype": "fill", "key": d["key"], "payload": d, "order": 0, "pos": 0}
    return server.make_question(cand, {"mode": "fill", "rng": FixedRng(context_n), "all_items": []})


class FillModeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.db"
        server.init_db(self.db_path)
        self.conn = server.open_db(self.db_path)
        self.deck = server.get_deck(self.conn, "poems")
        self.items = server.load_items(self.conn, "poems")

    def tearDown(self) -> None:
        self.conn.close()
        self.tmp.cleanup()

    def test_yangzhouman_fill_uses_two_or_three_context_lines(self) -> None:
        item = next(it for it in self.items if it["id"] == "yangzhousman")
        defs = server.fill_defs(item)
        self.assertEqual(len(defs), 4)
        q2 = fill_question(item, "1:1", 2)
        self.assertEqual(q2["target"], "尽荠麦青青。")
        self.assertEqual(q2["answer"], "尽荠麦青青")
        self.assertEqual(q2["before_lines"], ["解鞍少驻初程。", "过春风十里，"])
        self.assertEqual(q2["after_lines"], ["自胡马窥江去后，", "废池乔木，"])
        self.assertEqual(q2["seg_before"], "过春风十里，")
        self.assertEqual(q2["seg_after"], "")
        self.assertEqual([h["char"] for h in q2["hard_chars"]], ["荠"])
        q3 = fill_question(item, "1:1", 3)
        self.assertEqual(q3["before_lines"], ["竹西佳处，", "解鞍少驻初程。", "过春风十里，"])
        self.assertEqual(q3["after_lines"], ["自胡马窥江去后，", "废池乔木，", "犹厌言兵。"])
        data = server.build_session(self.conn, self.deck, "fill", item["id"], "all", 0, False)
        for q in data["questions"]:
            self.assertGreaterEqual(len(q["before_lines"]), 2 if q["card_key"] != "0:2" else 1)
            self.assertLessEqual(len(q["before_lines"]), 3)
            self.assertGreaterEqual(len(q["after_lines"]), 2 if q["card_key"] != "1:1" else 1)
            self.assertLessEqual(len(q["after_lines"]), 3)

    def test_fill_defs_keys_unique_and_only_hard_char_clauses(self) -> None:
        total = 0
        for item in self.items:
            defs = server.fill_defs(item)
            keys = [d["key"] for d in defs]
            self.assertEqual(len(keys), len(set(keys)), item["title"])
            for d in defs:
                self.assertTrue(d["hard_chars"], (item["title"], d["key"]))
                self.assertTrue(any(h["char"] in d["clause"] for h in d["hard_chars"]))
                self.assertTrue(d["clause"].strip())
            total += len(defs)
        self.assertGreaterEqual(total, 400)
        item_ids = {(t, k) for it in self.items for t, k, _ in server.item_slots(it)}
        self.assertTrue(any(t == "fill" for t, _ in item_ids))

    def test_fill_neighbors_fall_back_across_segments_and_edges(self) -> None:
        item = {
            "id": "synthetic",
            "kind": "poem",
            "title": "测试",
            "content": {
                "segments": ["甲乙丙，丁戊己。", "庚辛荠。", "壬癸子。"],
                "hardChars": [{"char": "荠", "pinyin": "jì", "meaning": "荠菜"}],
            },
        }
        self.assertEqual(len(server.fill_defs(item)), 1)
        q = fill_question(item, server.fill_defs(item)[0]["key"], 2)
        self.assertEqual(q["before_lines"], ["甲乙丙，", "丁戊己。"])  # crosses segment boundary
        self.assertEqual(q["target"], "庚辛荠。")
        self.assertEqual(q["after_lines"], ["壬癸子。"])

        edge_item = {
            "id": "edge",
            "kind": "poem",
            "title": "边界",
            "content": {"segments": ["荠甲，乙丙。"], "hardChars": [{"char": "荠", "pinyin": "jì", "meaning": "荠菜"}]},
        }
        edge_defs = server.fill_defs(edge_item)
        q = fill_question(edge_item, edge_defs[0]["key"], 3)
        self.assertEqual(q["before_lines"], [])
        self.assertEqual(q["before"], "")
        self.assertEqual(q["after_lines"], ["乙丙。"])

    def test_fill_unlimited_count_not_forced_to_15(self) -> None:
        data = server.build_session(self.conn, self.deck, "fill", None, "all", 0, True)
        self.assertEqual(len(data["questions"]), data["total_available"])
        self.assertGreaterEqual(len(data["questions"]), 400)
        limited = server.build_session(self.conn, self.deck, "fill", None, "all", 10, True)
        self.assertEqual(len(limited["questions"]), 10)

    def test_fill_review_updates_srs_and_checkin(self) -> None:
        before = server.today_summary(self.conn)["reviews"]
        res = server.api_review(
            self.conn,
            {
                "item_id": "yangzhousman",
                "card_type": "fill",
                "card_key": "1:1",
                "grade": 2,
                "mode": "fill",
                "duration_ms": 1500,
            },
        )
        self.assertTrue(res["correct"])
        self.assertEqual(res["card"]["interval"], 1)
        self.assertEqual(res["today"]["reviews"], before + 1)
        row = self.conn.execute(
            "SELECT * FROM cards WHERE item_id = 'yangzhousman' AND card_type = 'fill' AND card_key = '1:1'"
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["last_grade"], 2)

        with self.assertRaises(server.APIError):
            server.api_review(
                self.conn,
                {"item_id": "yangzhousman", "card_type": "fill", "card_key": "99:99", "grade": 2, "mode": "fill"},
            )

    def test_cloze_adjacent_blanks_keep_between_punctuation(self) -> None:
        parts, blanks = server.make_cloze("一，二，三，四。")
        self.assertEqual(len(blanks), 2)
        self.assertEqual(blanks[0]["answers"], ["一"])
        self.assertEqual(blanks[1]["answers"], ["二"])
        # Both blanks are adjacent, and the comma between them stays visible.
        self.assertEqual(parts, [0, "，", 1, "，", "三，", "四。"])
        self.assertIn("，", parts)

    def test_cloze_question_includes_meaning_hint(self) -> None:
        item = next(it for it in self.items if it["id"] == "yangzhousman")
        cand = {
            "item": item,
            "ctype": "cloze",
            "key": "2",
            "payload": item["content"]["segments"][2],
            "order": 0,
            "pos": 0,
        }
        q = server.make_question(cand, {"mode": "cloze", "rng": random.Random(1), "all_items": []})
        self.assertIn("胡马窥江", q["meaning_hint"])
        # Punctuation is shown outside the blanks and the answer text has none.
        self.assertTrue(any(isinstance(p, str) and "，" in p for p in q["parts"]))

    def test_cloze_weights_prefer_key_sentences_over_edge_sentences(self) -> None:
        cands = server.build_candidates(self.items, "cloze")
        by_key = {(c["item"]["id"], c["key"]): c for c in cands}
        self.assertEqual(by_key[("yangzhousman", "0")]["weight"], 3.0)
        self.assertEqual(by_key[("yangzhousman", "1")]["weight"], 3.0)
        self.assertLess(by_key[("yangzhousman", "2")]["weight"], 3.0)
        # Full-text short poems keep a uniform full-recitation weight.
        self.assertEqual(by_key[("denggao", "0")]["weight"], 2.0)
        edge = next(c for c in cands if c["weight"] <= 0.5)
        key = next(c for c in cands if c["weight"] >= 3.0)
        self.assertLess(edge["weight"], key["weight"])

        class SeqRng:
            def __init__(self):
                self.vals = [0.5, 0.5]

            def random(self):
                return self.vals.pop(0)

        ordered = server.weighted_order([{"weight": 0.4, "id": "edge"}, {"weight": 3.0, "id": "key"}], SeqRng())
        self.assertEqual(ordered[0]["id"], "key")

    def test_hard_mode_mixes_fill_and_char_cards(self) -> None:
        data = server.build_session(self.conn, self.deck, "hard", None, "all", 0, False)
        modes = {q["mode"] for q in data["questions"]}
        self.assertEqual(modes, {"fill", "char"})
        card_types = {q["card_type"] for q in data["questions"]}
        self.assertEqual(card_types, {"fill", "char"})
        q = next(q for q in data["questions"] if q["mode"] == "fill")
        res = server.api_review(
            self.conn,
            {
                "item_id": q["item_id"],
                "card_type": q["card_type"],
                "card_key": q["card_key"],
                "grade": 2,
                "mode": q["mode"],
            },
        )
        self.assertTrue(res["correct"])

    def test_fill_forgot_requeue_due_today(self) -> None:
        res = server.api_review(
            self.conn,
            {
                "item_id": "yangzhousman",
                "card_type": "fill",
                "card_key": "1:1",
                "grade": 0,
                "mode": "fill",
            },
        )
        self.assertFalse(res["correct"])
        self.assertEqual(res["card"]["interval"], 0)
        self.assertEqual(res["card"]["due_date"], server.today_str())

    def test_bootstrap_and_stats_include_fill_task(self) -> None:
        boot = server.api_bootstrap(self.conn, {"deck": ["poems"]})
        task = next(t for t in boot["tasks"] if t["key"] == "fill")
        self.assertEqual(task["mode"], "fill")
        self.assertEqual(task["label"], "生僻字填空")
        self.assertGreaterEqual(task["total"], 400)
        stats = server.api_stats(self.conn, {"deck": ["poems"]})
        self.assertTrue(any(t["key"] == "fill" for t in stats["tasks"]))


class ItemManagementTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.db"
        server.init_db(self.db_path)
        self.conn = server.open_db(self.db_path)

    def tearDown(self) -> None:
        self.conn.close()
        self.tmp.cleanup()

    def test_add_edit_delete_poem_in_builtin_deck(self) -> None:
        before = server.api_library(self.conn, {"deck": ["poems"]})["total"]
        res = server.api_add_items(
            self.conn,
            {
                "deck_id": "poems",
                "title": "新增测试篇",
                "author": "测试作者",
                "dynasty": "宋",
                "volume": "自选",
                "content": "荠麦青青，春风十里。\n山高水长，后会有期。",
            },
        )
        item_id = res["created"][0]["id"]
        self.assertEqual(len(res["created"]), 1)
        lib = server.api_library(self.conn, {"deck": ["poems"]})
        self.assertEqual(lib["total"], before + 1)
        detail = server.api_item_detail(self.conn, item_id)
        self.assertEqual(detail["item"]["title"], "新增测试篇")
        self.assertEqual(detail["item"]["author"], "测试作者")
        self.assertEqual(detail["item"]["dynasty"], "宋")
        self.assertEqual(len(detail["content"]["segments"]), 2)
        self.assertEqual([h["char"] for h in detail["content"]["hardChars"]], ["荠"])

        upd = server.api_update_item(
            self.conn,
            item_id,
            {"title": "改名篇目", "author": "新作者", "dynasty": "唐", "content": "春风十里，荠麦青青。"},
        )
        self.assertTrue(upd["ok"])
        detail = server.api_item_detail(self.conn, item_id)
        self.assertEqual(detail["item"]["title"], "改名篇目")
        self.assertEqual(detail["item"]["author"], "新作者")
        self.assertEqual(detail["content"]["text"], ["春风十里，荠麦青青。"])
        self.assertEqual(len(detail["content"]["segments"]), 1)
        self.assertEqual([h["char"] for h in detail["content"]["hardChars"]], ["荠"])

        server.api_delete_item(self.conn, item_id)
        self.assertEqual(server.api_library(self.conn, {"deck": ["poems"]})["total"], before)
        with self.assertRaises(server.APIError):
            server.api_item_detail(self.conn, item_id)

    def test_edit_builtin_poem_preserves_cards_for_metadata_edit_and_keeps_valid_prompts(self) -> None:
        server.api_review(
            self.conn,
            {"item_id": "yangzhousman", "card_type": "cloze", "card_key": "0", "grade": 2, "mode": "cloze"},
        )
        server.api_update_item(self.conn, "yangzhousman", {"author": "姜夔（宋）"})
        card = self.conn.execute(
            "SELECT * FROM cards WHERE item_id = 'yangzhousman' AND card_type = 'cloze' AND card_key = '0'"
        ).fetchone()
        self.assertIsNotNone(card)
        self.assertEqual(server.api_item_detail(self.conn, "yangzhousman")["item"]["author"], "姜夔（宋）")
        detail = server.api_item_detail(self.conn, "yangzhousman")
        self.assertGreater(detail["content"]["promptCount"], 0)

        # Change text (typo fix keeps segments count): cloze cards stay, prompts that still match stay.
        old_text = detail["content"]["text"]
        new_text = [p.replace("淮左名都", "淮左名城", 1) if "淮左名都" in p else p for p in old_text]
        server.api_update_item(self.conn, "yangzhousman", {"content": "\n".join(new_text)})
        card = self.conn.execute(
            "SELECT * FROM cards WHERE item_id = 'yangzhousman' AND card_type = 'cloze' AND card_key = '0'"
        ).fetchone()
        self.assertIsNotNone(card)
        new_detail = server.api_item_detail(self.conn, "yangzhousman")
        self.assertIn("淮左名城", "".join(new_detail["content"]["text"]))
        self.assertGreater(new_detail["content"]["promptCount"], 0)
        # Every surviving prompt answer still occurs in the edited text.
        hay = server.normalize_answer("".join(new_detail["content"]["text"]))
        item = dict(self.conn.execute("SELECT * FROM items WHERE id = 'yangzhousman'").fetchone())
        item["content"] = server.json.loads(item["content"])
        for p in item["content"]["prompts"]:
            for alts in p["answers"]:
                alt_list = alts if isinstance(alts, list) else [alts]
                self.assertTrue(any(server.normalize_answer(a) in hay for a in alt_list))

    def test_delete_builtin_item_allowed(self) -> None:
        server.api_delete_item(self.conn, "lunyu12")
        with self.assertRaises(server.APIError):
            server.api_item_detail(self.conn, "lunyu12")
        self.assertEqual(server.api_library(self.conn, {"deck": ["poems"]})["total"], 59)

    def test_builtin_poems_match_authoritative_60_scope(self) -> None:
        items = server.load_items(self.conn, "poems")
        by_cat: dict[str, list[str]] = {}
        for it in items:
            by_cat.setdefault(it["category"], []).append(it["id"])
        self.assertEqual(len(items), 60)
        self.assertEqual(len(by_cat["必修文言"]), 10)
        self.assertEqual(len(by_cat["选必文言"]), 10)
        self.assertEqual(len(by_cat["诗词曲"]), 40)
        self.assertNotIn("选修文言", by_cat)
        self.assertNotIn("教材拓展", by_cat)
        self.assertNotIn("xiaoyaoyou", {it["id"] for it in items})
        self.assertNotIn("mang", {it["id"] for it in items})
        self.assertTrue(all(it["syllabus"] for it in items))

    def test_builtin_texts_follow_pdf_proofreading(self) -> None:
        items = {it["id"]: it for it in server.load_items(self.conn, "poems")}
        text = {k: "".join(v["content"]["text"]) for k, v in items.items()}
        self.assertIn("思国之理", text["jiantaishisi"])
        self.assertIn("“离骚”者，犹离忧也", text["quyuanliezhuan"])
        self.assertNotIn("项脊生曰", text["xiangjixuanzhi"])
        self.assertNotIn("长太息以掩涕兮", text["lisao"])
        self.assertTrue(text["lisao"].endswith("来吾道夫先路！"))
        self.assertIn("【正宫】【端正好】", text["changting-songbei"])
        self.assertIn("岂独伶人也哉？", text["wudailingguan"])
        self.assertNotIn("作《伶官传》", text["wudailingguan"])
        self.assertIn("（《学而》）", text["lunyu12"])
        self.assertIn("至暮夜月明", text["shizhongshan"])

    def test_recite_module_removed(self) -> None:
        deck = server.get_deck(self.conn, "poems")
        with self.assertRaises(server.APIError):
            server.build_session(self.conn, deck, "recite", None, "all", 10, False)
        item = next(it for it in server.load_items(self.conn, "poems") if it["id"] == "yangzhousman")
        self.assertNotIn("recite", {t for t, _, _ in server.item_slots(item)})
        self.assertNotIn("recite", server.CARD_LABELS)
        self.assertNotIn("recite", server.MODE_TO_CARD)

    def test_update_word_item(self) -> None:
        deck = server.api_create_deck(self.conn, {"name": "测试单词", "kind": "word"})["deck"]
        created = server.api_add_items(
            self.conn,
            {"deck_id": deck["id"], "words": [{"word": "adapt", "meaning": "适应", "example": "Adapt to it."}]},
        )
        item_id = created["created"][0]["id"]
        server.api_update_item(
            self.conn,
            item_id,
            {"word": "adapt", "meaning": "适应；改编", "example": "He adapted quickly.", "phonetic": "/əˈdæpt/"},
        )
        detail = server.api_item_detail(self.conn, item_id)
        self.assertEqual(detail["content"]["meaning"], "适应；改编")
        self.assertEqual(detail["content"]["example"], "He adapted quickly.")
        self.assertEqual(detail["content"]["phonetic"], "/əˈdæpt/")
        with self.assertRaises(server.APIError):
            server.api_update_item(self.conn, item_id, {"word": "", "meaning": ""})


class NoteModeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.db"
        server.init_db(self.db_path)
        self.conn = server.open_db(self.db_path)
        self.deck = server.get_deck(self.conn, "poems")
        self.items = server.load_items(self.conn, "poems")

    def tearDown(self) -> None:
        self.conn.close()
        self.tmp.cleanup()

    def test_annotations_match_pdf_extraction(self) -> None:
        items = {it["id"]: it for it in self.items}
        total = 0
        for item in items.values():
            anns = item["content"].get("annotations") or []
            self.assertTrue(anns, item["title"])
            self.assertNotIn("notes", item["content"], item["title"])
            for a in anns:
                sent = a["sentence"]
                ts, te = a["term_start"], a["term_end"]
                self.assertTrue(0 <= ts < te <= len(sent), (item["id"], a["term"]))
                self.assertEqual(sent[ts:te], a["term"], (item["id"], a["term"]))
                self.assertTrue(a["answer"].strip(), (item["id"], a["term"]))
            total += len(anns)
        self.assertEqual(total, 1367)

        def find(item_id: str, term: str) -> dict:
            return next(a for a in items[item_id]["content"]["annotations"] if a["term"] == term)

        a = find("shishuo", "三人行，则必有我师")
        self.assertIn("《论语·述而》", a["answer"])
        a = find("epenggongfu", "盘盘焉，囷囷焉，蜂房水涡")
        self.assertIn("囷囷，曲折回旋的样子", a["answer"])
        self.assertEqual(a["pinyin"], "qūn")
        a = find("quanxue", "𫐐")
        self.assertIn("同“煣”", a["answer"])
        a = find("yange-xing", "摐金伐鼓")
        self.assertIn("摐，撞击", a["answer"])
        a = find("guoqinlun", "锄耰棘矜，非铦于钩戟长铩也")
        self.assertIn("耰，同“櫌”", a["answer"])
        self.assertEqual(find("shudaonan", "巉岩")["answer"], "高而险的山岩。")
        a = find("pipaxing", "元和十年")
        self.assertEqual(a["answer"], "公元815年。元和，唐宪宗的年号（806—820）。")
        self.assertEqual(a["sentence"], "元和十年，予左迁九江郡司马。")
        a = find("yangzhousman", "黍离之悲")
        self.assertEqual(a["sentence"], "千岩老人以为有黍离之悲也。")
        a = find("changting-songbei", "晓来谁染霜林醉？总是离人泪。")
        self.assertIn("离人带血的眼泪", a["answer"])
        # 打印页上的重复排版注释（如师说页开头的《劝学》注）不应混入本篇。
        shishuo_terms = {a["term"] for a in items["shishuo"]["content"]["annotations"]}
        self.assertNotIn("骐骥", shishuo_terms)
        self.assertNotIn("驽马十驾", shishuo_terms)
        dts_terms = {a["term"] for a in items["dengtaishan"]["content"]["annotations"]}
        self.assertNotIn("盖将自其变者而观之，则天地曾不能以一瞬", dts_terms)

    def test_note_mode_session_question_and_hint(self) -> None:
        boot = server.api_bootstrap(self.conn, {})
        task = next(t for t in boot["tasks"] if t["key"] == "note")
        self.assertEqual(task["total"], 1367)
        self.assertEqual(task["mode"], "note")

        item = next(it for it in self.items if it["id"] == "epenggongfu")
        self.assertIn("note", {t for t, _, _ in server.item_slots(item)})
        data = server.build_session(self.conn, self.deck, "note", item["id"], "all", 0, False)
        self.assertEqual(len(data["questions"]), 42)
        q = next(q for q in data["questions"] if q["term"] == "盘盘焉，囷囷焉，蜂房水涡")
        self.assertEqual(q["mode"], "note")
        self.assertEqual(q["card_type"], "note")
        self.assertEqual(q["before"] + q["term"] + q["after"], q["sentence"])
        self.assertIn("囷囷，曲折回旋的样子", q["answer"])
        self.assertIn("读音：qūn", q["hint"])
        self.assertIn("开头为「回」", q["hint"])

        pipes = server.api_item_detail(self.conn, "pipaxing")["content"]
        self.assertEqual(len(pipes["annotations"]), 76)
        self.assertEqual(pipes["annotationCount"], 76)

    def test_note_mode_review_updates_srs(self) -> None:
        res = server.api_review(
            self.conn,
            {"item_id": "lunyu12", "card_type": "note", "card_key": "0", "mode": "note", "grade": 2, "duration_ms": 900},
        )
        self.assertTrue(res["correct"])
        self.assertEqual(res["card"]["interval"], 1)
        row = self.conn.execute(
            "SELECT * FROM cards WHERE item_id = 'lunyu12' AND card_type = 'note' AND card_key = '0'"
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["last_grade"], 2)
        with self.assertRaises(server.APIError):
            server.api_review(
                self.conn,
                {"item_id": "lunyu12", "card_type": "note", "card_key": "999", "mode": "note", "grade": 2},
            )

    def test_edit_text_clears_annotations_and_note_cards(self) -> None:
        server.api_review(
            self.conn,
            {"item_id": "yangzhousman", "card_type": "note", "card_key": "0", "mode": "note", "grade": 2},
        )
        detail = server.api_item_detail(self.conn, "yangzhousman")
        new_text = [p.replace("淮左名都", "淮左名城", 1) if "淮左名都" in p else p for p in detail["content"]["text"]]
        server.api_update_item(self.conn, "yangzhousman", {"content": "\n".join(new_text)})
        new_detail = server.api_item_detail(self.conn, "yangzhousman")
        self.assertEqual(new_detail["content"]["annotations"], [])
        self.assertEqual(new_detail["content"]["annotationCount"], 0)
        row = self.conn.execute(
            "SELECT * FROM cards WHERE item_id = 'yangzhousman' AND card_type = 'note'"
        ).fetchone()
        self.assertIsNone(row)


if __name__ == "__main__":
    unittest.main()
