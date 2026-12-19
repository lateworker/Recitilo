"""Extract 课下注释 from the authoritative PDF and align them to 原文 / corpus text.

依赖 PyMuPDF（仅开发校对用，服务运行不需要）：`pip install pymupdf`。
用法：`python tools/extract_annotations.py [out_dir]`
输出（默认写到系统临时目录下的 recitilo_annotations/）：
  annotations_raw.json    - 逐页解析结果（正文含注码位置、页下注释条目）
  annotations_mapped.json - 与原文/语料对齐后的 term/answer/sentence/offset
  annotations_report.txt  - 数量与对齐诊断报告（每条正文注码都应有对应注释）

校验逻辑：正文注码与页下注释按出现顺序对齐，并用「方括号内词条应出现在注码前原文」
互验；打印页上残留的重复注释（如师说页开头的劝学注）会被识别为 stray 跳过。
"""
import glob, json, re, sys, tempfile, difflib
from pathlib import Path
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF = glob.glob(str(ROOT / '*.pdf'))[0]
CORPUS = str(ROOT / 'data' / 'corpus.json')
OUT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.gettempdir()) / 'recitilo_annotations'
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_RAW = str(OUT_DIR / 'annotations_raw.json')
OUT_MAPPED = str(OUT_DIR / 'annotations_mapped.json')
REPORT = str(OUT_DIR / 'annotations_report.txt')

STARTS = [
    (6, '《论语》十二章'), (8, '劝学'), (9, '屈原列传'), (10, '谏太宗十思疏'),
    (12, '师说'), (14, '阿房宫赋'), (16, '六国论'), (18, '答司马谏议书'),
    (20, '赤壁赋'), (23, '项脊轩志'), (25, '子路、曾皙、冉有、公西华侍坐'),
    (27, '报任安书（节选）'), (28, '过秦论'), (31, '礼运（节选）'), (32, '陈情表'),
    (34, '归去来兮辞（并序）'), (37, '种树郭橐驼传'), (39, '五代史伶官传序'),
    (41, '石钟山记'), (43, '登泰山记'), (45, '静女'), (46, '无衣'),
    (47, '离骚（节选）'), (48, '涉江采芙蓉'), (49, '短歌行'), (50, '归园田居（其一）'),
    (51, '拟行路难（其四）'), (52, '春江花月夜'), (54, '山居秋暝'), (55, '蜀道难'),
    (57, '梦游天姥吟留别'), (59, '将进酒'), (60, '燕歌行（并序）'), (62, '蜀相'),
    (63, '客至'), (64, '登高'), (65, '登岳阳楼'), (66, '琵琶行（并序）'),
    (69, '李凭箜篌引'), (70, '菩萨蛮'), (71, '锦瑟'), (72, '虞美人'), (73, '望海潮'),
    (74, '桂枝香·金陵怀古'), (75, '江城子·乙卯正月二十日夜记梦'), (76, '念奴娇·赤壁怀古'),
    (77, '登快阁'), (78, '鹊桥仙'), (79, '苏幕遮'), (80, '声声慢'), (81, '书愤'),
    (82, '临安春雨初霁'), (83, '念奴娇·过洞庭'), (84, '永遇乐·京口北固亭怀古'),
    (85, '菩萨蛮·书江西造口壁'), (86, '青玉案·元夕'), (87, '贺新郎'), (88, '扬州慢'),
    (90, '长亭送别'), (91, '朝天子·咏喇叭'),
]

TITLE_TO_ID = {
    '《论语》十二章': 'lunyu12', '劝学': 'quanxue', '屈原列传': 'quyuanliezhuan',
    '谏太宗十思疏': 'jiantaishisi', '师说': 'shishuo', '阿房宫赋': 'epenggongfu',
    '六国论': 'liuguolun', '答司马谏议书': 'dasijianyishu', '赤壁赋': 'chibifu',
    '项脊轩志': 'xiangjixuanzhi', '子路、曾皙、冉有、公西华侍坐': 'zilu-shizhe',
    '报任安书（节选）': 'baoranan', '过秦论': 'guoqinlun', '礼运（节选）': 'liyun',
    '陈情表': 'chenqingbiao', '归去来兮辞（并序）': 'guiqulaixici',
    '种树郭橐驼传': 'zhongshu-guotuotuo', '五代史伶官传序': 'wudailingguan',
    '石钟山记': 'shizhongshan', '登泰山记': 'dengtaishan', '静女': 'jingnv', '无衣': 'wuyi',
    '离骚（节选）': 'lisao', '涉江采芙蓉': 'shejiang', '短歌行': 'duange',
    '归园田居（其一）': 'guiyuantianju', '拟行路难（其四）': 'niluonan',
    '春江花月夜': 'chunjianghuayue', '山居秋暝': 'shanjuqiuming', '蜀道难': 'shudaonan',
    '梦游天姥吟留别': 'mengyoutianmu', '将进酒': 'jiangjinjiu', '燕歌行（并序）': 'yange-xing',
    '蜀相': 'shuxiang', '客至': 'kezhi', '登高': 'denggao', '登岳阳楼': 'dengyueyanglou',
    '琵琶行（并序）': 'pipaxing', '李凭箜篌引': 'lipeng', '菩萨蛮': 'pusaman-wentingyun',
    '锦瑟': 'jinse', '虞美人': 'yumeiren', '望海潮': 'wanghaichao',
    '桂枝香·金陵怀古': 'guizhixiang', '江城子·乙卯正月二十日夜记梦': 'jiangchengzi-yimao',
    '念奴娇·赤壁怀古': 'niannujiao-chibi', '登快阁': 'dengkuai-ge', '鹊桥仙': 'qiqiaoxian',
    '苏幕遮': 'sumuzhe', '声声慢': 'shengshenman', '书愤': 'shufen',
    '临安春雨初霁': 'linanchunyu', '念奴娇·过洞庭': 'niannujiao-gudong',
    '永遇乐·京口北固亭怀古': 'yongyule', '菩萨蛮·书江西造口壁': 'pusaman-zaoxiang',
    '青玉案·元夕': 'qingyu-an', '贺新郎': 'hexinlao', '扬州慢': 'yangzhousman',
    '长亭送别': 'changting-songbei', '朝天子·咏喇叭': 'chaotianzi',
}

# corpus 未收录的「并序」序文：PDF 序文起始标志（用于截去标题/作者）
PREFACE_START = {
    'pipaxing': '元和十年',
    'yange-xing': '开元二十六年',
    'yangzhousman': '淳熙丙申至日',
}

BRACKET_RE = re.compile(r'([〔﹝\[])(.*?)([〕﹞\]])')
CTRL_RE = re.compile(r'[\x00-\x1f\x7f]')
PINYIN_PAREN_RE = re.compile(r'[（(][^（）()]*?[A-Za-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜüńňɡ·\s-]+[）)]')
ANY_PAREN_RE = re.compile(r'[（(][^（）()]*[）)]')
ROPE_RE = re.compile(r'^(?:[a-z]|[@#]\d+)$')
UNDERLINE_RE = re.compile(r'^[_＿\-\s]+$')
PUNCT_MAP = {',': '，', ';': '；', ':': '：', '?': '？', '!': '！'}
DROP_CHARS = set('‘’“”「」『』')


def is_circled(ch):
    return '\u2460' <= ch <= '\u24ff' or '\u3251' <= ch <= '\u325f' or '\u32b1' <= ch <= '\u33ff'


def strip_ctrl(s: str) -> str:
    return CTRL_RE.sub('', s)


def detect_marker_span(s):
    txt = strip_ctrl(s['text']).strip()
    if not txt:
        return None
    if 'RopeSequence' in s['font'] and ROPE_RE.match(txt):
        return txt
    if len(txt) == 1 and is_circled(txt):
        return txt
    return None


def collect_spans(page, pno):
    spans = []
    for block in page.get_text('rawdict')['blocks']:
        if block.get('type') != 0:
            continue
        for line in block['lines']:
            for s in line['spans']:
                txt = ''.join(c['c'] for c in s.get('chars', []))
                if not txt.strip():
                    continue
                tok = detect_marker_span({'text': txt, 'font': s['font']})
                b = s['bbox']
                o = s['origin']
                is_rope = 'RopeSequence' in s['font']
                base = o[1]
                if tok is not None:
                    adj = o[1] + (0.8 * s['size'] if is_rope else s['size'])
                else:
                    adj = o[1]
                chars = []
                if tok is None:
                    for c in s.get('chars', []):
                        cb = c['bbox']
                        chars.append({'c': c['c'], 'x0': cb[0], 'x1': cb[2]})
                spans.append({
                    'page': pno, 'x0': b[0], 'y0': b[1], 'x1': b[2], 'y1': b[3],
                    'base': base, 'adj': adj,
                    'size': s['size'], 'font': s['font'], 'text': txt,
                    'tok': tok, 'is_marker': tok is not None, 'chars': chars,
                })
    return spans


def cluster_rows(spans, ytol=4.5, xsplit=None):
    spans = sorted(spans, key=lambda s: (s['base'], s['x0']))
    rows = []
    for s in spans:
        best = None
        for r in rows:
            if abs(r['base'] - s['base']) <= ytol:
                if xsplit is not None and (r['x0'] < xsplit) != (s['x0'] < xsplit):
                    continue
                if best is None or abs(r['base'] - s['base']) < abs(best['base'] - s['base']):
                    best = r
        if best is not None:
            best['spans'].append(s)
            best['x0'] = min(best['x0'], s['x0'])
        else:
            rows.append({'base': s['base'], 'x0': s['x0'], 'spans': [s]})
    for r in rows:
        r['spans'].sort(key=lambda s: s['x0'])
        r['x0'] = r['spans'][0]['x0']
        r['base'] = sum(s['base'] for s in r['spans']) / len(r['spans'])
    return rows


def parse_article(doc, start, end):
    pages = list(range(start - 1, end))
    page_data = []
    for pno in pages:
        page = doc[pno]
        spans = collect_spans(page, pno + 1)
        cut_y = None
        for s in spans:
            if '学习提示' in s['text'].replace(' ', '') and s['size'] >= 13:
                cut_y = s['y0'] - 2
                break

        # exclude page-number footers (10pt digits at page bottom)
        def is_footer(s):
            return bool(re.fullmatch(r'\d+', strip_ctrl(s['text']).strip())) and s['size'] >= 9.5 and s['y0'] > 790

        spans = [s for s in spans if not is_footer(s)]

        large = [s for s in spans if (not s['is_marker']) and s['size'] >= 10.4 and not UNDERLINE_RE.match(s['text'].strip())]
        if large:
            note_zone_start = max(s['y1'] for s in large) - 2
        else:
            note_zone_start = 0

        # ---- notes ----
        small_all = [s for s in spans if (not s['is_marker'] and s['size'] <= 10.2 and s['size'] >= 4.0)
                     or (s['is_marker'] and s['size'] <= 11.0)]
        small_note = [s for s in small_all if s['y0'] >= note_zone_start]
        note_rows = cluster_rows(small_note, ytol=4.5, xsplit=297.0)

        def row_leading_marker(row):
            rspans = row['spans']
            first = rspans[0]
            if first['is_marker']:
                rest = ''.join(s['text'] for s in rspans[1:])
                return first['tok'], rest
            txt = ''.join(s['text'] for s in rspans)
            core = strip_ctrl(txt).lstrip()
            if core and is_circled(core[0]):
                rest_parts = []
                for s in rspans:
                    t = strip_ctrl(s['text']).lstrip()
                    if t and is_circled(t[0]):
                        t = t[1:]
                    rest_parts.append(t)
                return core[0], ''.join(rest_parts)
            return None, txt

        marker_row_entries = [(r, *row_leading_marker(r)) for r in note_rows]
        marker_rows = [(r, tok, rest) for (r, tok, rest) in marker_row_entries if tok]
        entries = []
        if marker_rows:
            min_marker_base = min(r['base'] for r, _, _ in marker_rows)
            note_rows_ok = [x for x in marker_row_entries if x[0]['base'] >= min_marker_base - 10]
            clean_rows = []
            for r, tok, rest in note_rows_ok:
                full = ''.join(s['text'] for s in r['spans']).strip()
                if re.fullmatch(r'\d+', full) or re.fullmatch(r'[_＿\-\s]+', full):
                    continue
                clean_rows.append((r, tok, rest))
            left = sorted([x for x in clean_rows if x[0]['x0'] < 297], key=lambda x: (x[0]['base'], x[0]['x0']))
            right = sorted([x for x in clean_rows if x[0]['x0'] >= 297], key=lambda x: (x[0]['base'], x[0]['x0']))
            cur = None
            for col, colrows in enumerate((left, right)):
                for r, tok, rest in colrows:
                    if tok:
                        if cur is not None:
                            entries.append(cur)
                        cur = {'token': tok, 'text': rest, 'page': pno + 1, 'col': col, 'y': round(r['base'], 1)}
                    else:
                        if cur is None:
                            cur = {'token': '', 'text': rest, 'page': pno + 1, 'col': col, 'y': round(r['base'], 1)}
                        else:
                            cur['text'] += rest
            if cur is not None:
                entries.append(cur)
        for e in entries:
            e['text'] = re.sub(r'\s+', '', strip_ctrl(e['text']))

        # ---- body (char-level x ordering so inline markers land in the right place) ----
        note_min_base = min((r['base'] for r, _, _ in marker_rows), default=None)
        body_spans = []
        for s in spans:
            if s['is_marker'] and s['size'] < 11.0:
                if note_min_base is not None and s['base'] >= note_min_base - 6:
                    continue
                body_spans.append(dict(s, base=s['adj']))
            elif (not s['is_marker']) and s['size'] >= 10.4:
                if cut_y is not None and s['y0'] >= cut_y:
                    continue
                if UNDERLINE_RE.match(s['text'].strip()):
                    continue
                body_spans.append(s)
        body_rows = cluster_rows(body_spans, ytol=4.5)
        body_rows.sort(key=lambda r: (r['base'], r['x0']))
        page_text = ''
        markers = []
        for r in body_rows:
            pieces = []
            for s in r['spans']:
                if s['is_marker']:
                    pieces.append((s['x0'], 0, s['tok'], True))
                else:
                    for ch in s['chars']:
                        c = ch['c']
                        if c == '\x00':
                            continue
                        c = c.replace('\u3000', ' ').replace('\u2002', ' ').replace('\xa0', ' ')
                        if not c.strip():
                            continue
                        pieces.append((ch['x0'], 1, c, False))
            pieces.sort(key=lambda p: (p[0], p[1]))
            for _, _, val, is_m in pieces:
                if is_m:
                    markers.append({'token': val, 'pos': len(page_text), 'page': pno + 1, 'x': 0})
                else:
                    page_text += val
        page_data.append({'page': pno + 1, 'text': page_text, 'markers': markers, 'notes': entries})
    return page_data


# PDF 字库缺字修复（以 PDF 渲染页面逐字核对）：(term_raw 片段, 修复前, 修复后)
MISSING_GLYPH_PATCHES = [
    ('（yōu）棘矜', '锋利。，同“”，', '锋利。耰，同“櫌”，'),
    ('（chuānɡ）金伐鼓', '指挥信号。，撞击。', '指挥信号。摐，撞击。'),
]


def fix_missing(text, term_raw=''):
    text = text.replace('\ue296', '囷')
    for key, bad, good in MISSING_GLYPH_PATCHES:
        if key in term_raw and bad in text:
            text = text.replace(bad, good)
    if text.count('“') == text.count('”') + 1 and text.endswith('！'):
        text += '”'
    return text


def split_note(text):
    text = text.strip()
    m = BRACKET_RE.search(text)
    if not m:
        return {'bracketed': False, 'term_raw': '', 'term_clean': '', 'pinyin': '', 'answer': fix_missing(text), 'raw': text}
    term_raw = m.group(2).strip()
    answer = fix_missing((text[:m.start()] + text[m.end():]).strip(), term_raw)
    pin = ' '.join(p.group(0)[1:-1] for p in PINYIN_PAREN_RE.finditer(term_raw)).strip()
    term_clean = clean_term(term_raw)
    return {'bracketed': True, 'term_raw': term_raw, 'term_clean': term_clean, 'pinyin': pin,
            'answer': answer, 'raw': text}


def clean_term(term_raw):
    t = ANY_PAREN_RE.sub('', term_raw)
    t = t.replace('\ue296', '囷')
    t = re.sub(r'\s+', '', t)
    out = []
    for ch in t:
        if ch in DROP_CHARS:
            continue
        out.append(PUNCT_MAP.get(ch, ch))
    return ''.join(out)


def norm_text_map(s):
    """Return normalized string plus (start,end) raw indices for each normalized char."""
    chars, starts, ends = [], [], []
    for i, ch in enumerate(s):
        if ch.isspace() or ch in DROP_CHARS:
            continue
        c = PUNCT_MAP.get(ch, ch)
        c = c.replace('\ue296', '囷')
        chars.append(c)
        starts.append(i)
        ends.append(i + 1)
    return ''.join(chars), starts, ends


def norm_ctx(s):
    return norm_text_map(s)[0]


def align_page(markers, notes, page_text):
    M, N = len(markers), len(notes)
    if M == 0 and N == 0:
        return []
    note_info = [split_note(n['text']) for n in notes]

    def score(i, j):
        m = markers[i]
        info = note_info[j]
        ctx = norm_ctx(page_text[:m['pos']][-40:])
        if info['bracketed']:
            term = info['term_clean']
            if term and ctx.endswith(term):
                return 3.0
            if term and term in ctx[-len(term) - 4:]:
                return 1.5
            return 0.0
        return 1.0 if m['pos'] < 30 else 0.2

    NEG = -1e9
    dp = [[NEG] * (N + 1) for _ in range(M + 1)]
    back = [[None] * (N + 1) for _ in range(M + 1)]
    sc_tbl = {}
    dp[0][0] = 0.0
    for i in range(M + 1):
        for j in range(N + 1):
            if dp[i][j] < NEG / 2:
                continue
            if j < N:
                if dp[i][j] > dp[i][j + 1]:
                    dp[i][j + 1] = dp[i][j]
                    back[i][j + 1] = ('skip_note', i, j)
            if i < M and j < N:
                sc = score(i, j)
                sc_tbl[(i, j)] = sc
                if dp[i][j] + sc > dp[i + 1][j + 1]:
                    dp[i + 1][j + 1] = dp[i][j] + sc
                    back[i + 1][j + 1] = ('match', i, j)
            if i < M:
                if dp[i][j] - 20.0 > dp[i + 1][j]:
                    dp[i + 1][j] = dp[i][j] - 20.0
                    back[i + 1][j] = ('skip_marker', i, j)
    i, j = M, N
    pairs = []
    while i > 0 or j > 0:
        step = back[i][j]
        if step is None:
            break
        op, pi, pj = step
        if op == 'match':
            pairs.append((pi, pj, sc_tbl.get((pi, pj), 0.0)))
            i, j = pi, pj
        else:
            i, j = pi, pj
    pairs.reverse()
    matched_markers = {pi for pi, _, _ in pairs}
    out = [(pi, pj, sc) for pi, pj, sc in pairs]
    for i in range(M):
        if i not in matched_markers:
            out.append((i, None, 0.0))
    out.sort()
    return out


def locate_span_in_text(text, cpos, term_raw, label='corpus'):
    """Locate term (cleaned) in text near cpos. Returns (start, end, matched) or None."""
    term = clean_term(term_raw)
    back = 90 if ('……' in term or '...' in term) else len(term) + 14
    wstart = max(0, cpos - back)
    wend = min(len(text), cpos + 10)
    window = text[wstart:wend]
    nw, starts, ends = norm_text_map(window)
    norm_cpos = None
    raw_cpos = cpos - wstart
    for k, (st, en) in enumerate(zip(starts, ends)):
        if st <= raw_cpos <= en:
            norm_cpos = k
            break
    if norm_cpos is None:
        norm_cpos = len(nw) if raw_cpos >= len(window) else 0

    def to_raw(ns, ne):
        return wstart + starts[ns], wstart + ends[ne - 1]

    def find_exact(t):
        # last occurrence ending at/before norm_cpos+2
        best = None
        start_search = 0
        while True:
            idx = nw.find(t, start_search)
            if idx < 0:
                break
            if idx + len(t) <= norm_cpos + 3:
                best = idx
            start_search = idx + 1
        return best

    lead_missing = 0
    m_lead = re.match(r'^(?:[（(][^（）()]*[）)])+', term_raw)
    if m_lead:
        lead_missing = len(PINYIN_PAREN_RE.findall(m_lead.group(0)))

    def extend_lead(s, e):
        if lead_missing:
            s = max(0, s - lead_missing)
        return s, e

    if not term:
        # 原文该字在 PDF 文本层缺失（如「𫐐」）：取标记位前一个字/后一个字
        if 0 <= cpos < len(text):
            return cpos, cpos + 1, False
        return None

    if '……' in term or '...' in term:
        parts = [p for p in re.split(r'……|\.\.\.', term) if p]
        if parts:
            first_idx = find_exact(parts[0])
            last_idx = find_exact(parts[-1]) if len(parts) > 1 else first_idx
            if first_idx is not None and last_idx is not None and last_idx >= first_idx:
                s, _ = to_raw(first_idx, first_idx + len(parts[0]))
                _, e = to_raw(last_idx, last_idx + len(parts[-1]))
                s, e = extend_lead(s, e)
                return s, e, True

    idx = find_exact(term)
    if idx is not None:
        s, e = to_raw(idx, idx + len(term))
        s, e = extend_lead(s, e)
        return s, e, True

    # 「“晓来”二句」式引文概括：去掉句数后缀后按引文定位
    m = re.match(r'^(.*?)([二三四五六七八九十两]句|[二三四五六七八九十两]联)$', term)
    if m and m.group(1):
        q = m.group(1).strip('“”"「」')
        idx = find_exact(q)
        if idx is not None:
            s, _ = to_raw(idx, idx + len(q))
            # 引文概括（如“晓来”二句）覆盖到注码所在句末
            e = cpos
            while e < len(text) and text[e] in '。！？，；”’':
                e += 1
            return s, e, False

    # fuzzy: allow 1-2 missing glyphs (e.g. 「耰」「囷」)
    best = None
    lo = max(0, norm_cpos - len(term) - 6)
    hi = min(len(nw), norm_cpos + 3)
    for ns in range(lo, hi):
        for ln in range(max(1, len(term) - 2), len(term) + 4):
            ne = ns + ln
            if ne > len(nw):
                continue
            if abs(ne - (norm_cpos + 1)) > 5:
                continue
            cand = nw[ns:ne]
            if abs(len(cand) - len(term)) > 3:
                continue
            r = difflib.SequenceMatcher(None, cand, term, autojunk=False).ratio()
            if best is None or r > best[0]:
                best = (r, ns, ne)
    if best and best[0] >= 0.74:
        s, e = to_raw(best[1], best[2])
        return s, e, False
    return None


def sentence_span_from_text(text, start, end):
    """Find enclosing sentence [s,e) in text for span [start,end)."""
    enders = '。！？'
    # start: after previous ender (and closing quotes)
    s = start
    i = start - 1
    while i >= 0:
        if text[i] in enders:
            s = i + 1
            break
        i -= 1
    while s < len(text) and text[s] in '”’"\'」』）\n ':
        s += 1
    e = end
    j = end
    while j < len(text):
        if text[j] in enders:
            e = j + 1
            while e < len(text) and text[e] in '”’"\'」』':
                e += 1
            break
        j += 1
    if e < end:
        e = len(text)
    return s, e


def split_sentences_with_offsets(text):
    out = []
    start = 0
    i = 0
    while i < len(text):
        if text[i] in '。！？':
            e = i + 1
            while e < len(text) and text[e] in '”’"\'」』':
                e += 1
            out.append((start, e))
            start = e
            i = e
        else:
            i += 1
    if start < len(text):
        out.append((start, len(text)))
    return out


def main():
    doc = pymupdf.open(PDF)
    corpus = json.load(open(CORPUS, encoding='utf-8'))
    items = {it['id']: it for it in corpus['items']}
    raw_out = []
    mapped_out = []
    report = []

    for i, (sp, title) in enumerate(STARTS):
        ep = STARTS[i + 1][0] - 1 if i + 1 < len(STARTS) else 91
        item_id = TITLE_TO_ID[title]
        item = items[item_id]
        pages = parse_article(doc, sp, ep)
        raw_out.append({'index': i + 1, 'id': item_id, 'title': title, 'start': sp, 'end': ep, 'pages': pages})

        report.append(f"=== {i+1:02d} {title} ({item_id}) pages {sp}-{ep} ===")
        annotations = []
        issues = []
        pdf_text_all = ''
        page_maps = []
        for pd in pages:
            base_off = len(pdf_text_all)
            pdf_text_all += pd['text']
            page_maps.append((pd, base_off))

        for pd, base_off in page_maps:
            mp = pd['markers']
            nt = pd['notes']
            report.append(f"  p{pd['page']}: markers={len(mp)} notes={len(nt)}")
            aligned = align_page(mp, nt, pd['text'])
            used = set()
            for mi, nj, sc in aligned:
                m = mp[mi]
                if nj is None:
                    issues.append(f"unmatched marker p{pd['page']} tok={m['token']!r}")
                    report.append(f"    !! UNMATCHED marker#{mi} tok={m['token']!r} ctx={pd['text'][max(0,m['pos']-15):m['pos']]!r}")
                    continue
                used.add(nj)
                n = nt[nj]
                info = split_note(n['text'])
                annotations.append({
                    'page': pd['page'], 'col': n['col'], 'note_token': n['token'],
                    'marker_token': m['token'], 'pdf_pos': base_off + m['pos'],
                    'score': sc, **info,
                })
                if info['bracketed'] and sc < 1.5:
                    ctx = pd['text'][max(0, m['pos'] - 20):m['pos']]
                    report.append(f"    ?? weak match tok={m['token']!r}->{n['token']!r} term={info['term_clean']!r} ctx={ctx!r} ans={info['answer'][:24]!r}")
            for nj, n in enumerate(nt):
                if nj not in used:
                    report.append(f"    ~~ stray note p{pd['page']} col{n['col']} tok={n['token']!r} text={n['text'][:40]!r}")

        C = ''.join(item['text'])
        segs = item['segments']
        seg_offsets = []
        acc = 0
        for seg in segs:
            seg_offsets.append((acc, acc + len(seg)))
            acc += len(seg)

        sm = difflib.SequenceMatcher(None, pdf_text_all, C, autojunk=False)
        mblocks = [b for b in sm.get_matching_blocks() if b.size > 0]
        prefix_end = mblocks[0].a if mblocks else 0
        # PDF-only preface handling
        pref_start = None
        pref_text = ''
        if item_id in PREFACE_START:
            key = PREFACE_START[item_id]
            kpos = pdf_text_all.find(key)
            if kpos >= 0 and kpos < prefix_end:
                pref_start_abs = kpos
                pref_text = pdf_text_all[kpos:prefix_end]
        all_anns = []
        for a in annotations:
            if not a['bracketed'] and a['bracketed'] is False:
                continue
            # determine whether the marker lies in the PDF-only preface
            in_preface = pref_text != '' and a['pdf_pos'] < prefix_end
            if in_preface:
                rel_pos = a['pdf_pos'] - pref_start_abs
                loc = locate_span_in_text(pref_text, rel_pos, a['term_raw'], 'preface')
                if loc is None:
                    issues.append(f"preface term not located: {a['term_raw']!r} p{a['page']}")
                    report.append(f"    !! preface term not located: {a['term_raw']!r} pos={rel_pos} around={pref_text[max(0,rel_pos-16):rel_pos]!r}")
                    continue
                s, e, exact = loc
                term_display = pref_text[s:e]
                # sentence from PDF preface
                sent_spans = split_sentences_with_offsets(pref_text)
                sen_s, sen_e = sentence_span_from_text(pref_text, s, e)
                for ss, se in sent_spans:
                    if ss <= s < se:
                        sen_s, sen_e = ss, se
                        break
                sentence = pref_text[sen_s:sen_e]
                all_anns.append({
                    'term': term_display, 'pinyin': a['pinyin'], 'answer': a['answer'],
                    'sentence': sentence, 'term_start': s - sen_s, 'term_end': e - sen_s,
                    'page': a['page'], 'preface': True, 'raw_term': a['term_raw'],
                    'note_raw': a['raw'],
                })
                if not exact:
                    report.append(f"    ~~ preface fuzzy: {a['term_raw']!r} -> {term_display!r}")
                continue

            # map pdf offset to corpus offset
            def map_pos(p):
                for b in mblocks:
                    if b.a <= p <= b.a + b.size:
                        return b.b + (p - b.a)
                cand = None
                for b in mblocks:
                    if b.a + b.size <= p:
                        cand = b
                if cand is not None:
                    return cand.b + cand.size + (p - (cand.a + cand.size))
                if mblocks:
                    return max(0, p - mblocks[0].a + mblocks[0].b)
                return 0

            cpos = map_pos(a['pdf_pos'])
            loc = locate_span_in_text(C, cpos, a['term_raw'], 'corpus')
            if loc is None:
                issues.append(f"term not located: raw={a['term_raw']!r} ans={a['answer'][:24]!r} cpos={cpos} C_ctx={C[max(0,cpos-18):cpos]!r}")
                report.append(f"    !! term not located: raw={a['term_raw']!r} ans={a['answer'][:24]!r} C_ctx={C[max(0,cpos-18):cpos]!r}")
                continue
            s, e, exact = loc
            term_display = C[s:e]
            # sentences covering [s,e)
            first_seg = last_seg = None
            for si, (ss, se) in enumerate(seg_offsets):
                if se > s and ss < e:
                    if first_seg is None:
                        first_seg = si
                    last_seg = si
            if first_seg is None:
                # fallback: segment containing cpos
                for si, (ss, se) in enumerate(seg_offsets):
                    if ss <= cpos <= se:
                        first_seg = last_seg = si
                        break
            if first_seg is None:
                first_seg = last_seg = 0
            sen_s = seg_offsets[first_seg][0]
            sen_e = seg_offsets[last_seg][1]
            sentence = C[sen_s:sen_e]
            all_anns.append({
                'term': term_display, 'pinyin': a['pinyin'], 'answer': a['answer'],
                'sentence': sentence, 'term_start': s - sen_s, 'term_end': e - sen_s,
                'page': a['page'], 'preface': False, 'raw_term': a['term_raw'],
                'note_raw': a['raw'],
            })
            if not exact:
                report.append(f"    ~~ fuzzy located: {a['term_raw']!r} -> {term_display!r}")

        mapped_out.append({'id': item_id, 'title': title, 'annotations': all_anns, 'issues': issues,
                           'pdf_text': pdf_text_all, 'corpus_text': C})

    with open(OUT_RAW, 'w', encoding='utf-8') as f:
        json.dump(raw_out, f, ensure_ascii=False, indent=1)
    with open(OUT_MAPPED, 'w', encoding='utf-8') as f:
        json.dump(mapped_out, f, ensure_ascii=False, indent=1)
    with open(REPORT, 'w', encoding='utf-8') as f:
        f.write('\n'.join(report))
    print('done. total annotations:', sum(len(m['annotations']) for m in mapped_out))
    print('issues:', sum(len(m['issues']) for m in mapped_out))
    for m in mapped_out:
        if m['issues']:
            print(' ', m['id'], len(m['issues']))


if __name__ == '__main__':
    main()
