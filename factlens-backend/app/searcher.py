"""搜索源（多源链，beta 冲刺重写）。

主源：DuckDuckGo 网页搜索（html 版，任意查询都有真实网页结果，部署在海外服务器时可用）；
副源：DuckDuckGo 即时答案 / 可配置的 JSON 检索接口（百科类），补充权威词条；
补充：Bing 短关键词检索（对短词效果好，长句会被降级，因此只用于 ≤10 字的关键词）。
合并去重后按相关性排序，并对查询结果做短时缓存，避免重试时频繁请求外部接口被限流。
负责把一条"待核查断言"变成一组来源（标题 + 链接 + 摘要）。
"""

import html
import os
import re
import time
import urllib.parse

import requests

from .config import config

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    ),
    "Accept-Language": "zh-CN,zh;q=0.9",
}

_API = os.environ.get("SEARCH_API", "https://api.duckduckgo.com/")
_RESULT_BASE = os.environ.get("SEARCH_RESULT_BASE", "")
# Bing 网页搜索（beta 新增主检索源：任意查询都有结果，国内外均可访问）
_SEARCH_BING_URL = os.environ.get("SEARCH_BING_URL", "https://cn.bing.com/search")


class Source:
    """一条检索到的来源。"""

    def __init__(self, title: str, url: str, snippet: str, domain: str = ""):
        self.title = title
        self.url = url
        self.snippet = snippet
        self.domain = domain or _domain_of(url)

    def to_dict(self):
        return {
            "title": self.title,
            "url": self.url,
            "snippet": self.snippet,
            "domain": self.domain,
        }


def _domain_of(url: str) -> str:
    m = re.search(r"https?://([^/]+)", url or "")
    if not m:
        return ""
    return m.group(1).replace("www.", "")


def _clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text or "")
    return re.sub(r"\s+", " ", text).strip()


def _search_list_api(query: str, num: int) -> list:
    """检索式 JSON 接口（如百科 search 接口）：返回 {title, snippet, url} 列表。"""
    params = {
        "action": "query",
        "list": "search",
        "srsearch": query,
        "format": "json",
        "srlimit": str(num),
        "utf8": "1",
    }
    try:
        resp = requests.get(_API, params=params, headers=HEADERS, timeout=15)
    except Exception:
        return []
    if resp.status_code != 200:
        return []
    try:
        data = resp.json()
    except Exception:
        return []
    items = data.get("query", {}).get("search", []) or []
    results: list[Source] = []
    for it in items[:num]:
        title = (it.get("title") or "").strip()
        if not title:
            continue
        snippet = _clean(it.get("snippet", ""))
        url = _RESULT_BASE + urllib.parse.quote(title.replace(" ", "_"))
        results.append(Source(title, url, snippet))
    return results


def _search_ddg_html(query: str, num: int) -> list:
    """DuckDuckGo 网页搜索（POST html 端点）：解析 result__a 链接与 result__snippet 摘要。

    对任意查询都有真实网页结果（即时答案接口只覆盖百科实体），作为生产主检索源。
    国内网络不可达时会快速失败，由上层回退到其他源。
    """
    try:
        resp = requests.post(
            "https://html.duckduckgo.com/html/",
            data={"q": query},
            headers=HEADERS,
            timeout=12,
        )
    except Exception:
        return []
    if resp.status_code != 200:
        return []
    html_text = resp.text or ""
    links = re.findall(
        r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html_text, re.S
    )
    snippets = re.findall(
        r'<a[^>]+class="result__snippet"[^>]*>(.*?)</a>', html_text, re.S
    )
    results: list[Source] = []
    for i, (href, title_raw) in enumerate(links[:num]):
        href = html.unescape(href)
        # DDG 结果链接是重定向（/l/?uddg=<url>），还原真实地址
        m = re.search(r"[?&]uddg=([^&]+)", href)
        url = urllib.parse.unquote(m.group(1)) if m else href
        if not url.startswith("http"):
            continue
        title = _clean(re.sub(r"<[^>]+>", "", title_raw))
        snippet = _clean(re.sub(r"<[^>]+>", "", snippets[i])) if i < len(snippets) else ""
        if title and url:
            results.append(Source(title, url, snippet))
    return results


def _search_bing(query: str, num: int) -> list:
    """Bing 网页搜索：解析结果页的 b_algo 块（标题/链接/摘要）。

    相比即时答案接口，Bing 对任意查询都能返回结果，作为主检索源，
    解决“百科类接口只覆盖实体、普通说法查不到来源”的问题（alpha 遗留）。
    """
    params = {"q": query, "count": str(min(num * 4, 20)), "setlang": "zh-CN"}
    try:
        resp = requests.get(_SEARCH_BING_URL, params=params, headers=HEADERS, timeout=15)
    except Exception:
        return []
    if resp.status_code != 200:
        return []
    html_text = resp.text or ""
    items = re.findall(r'<li class="b_algo".*?</li>', html_text, re.S)
    results: list[Source] = []
    for it in items:
        m = re.search(r'<h2[^>]*><a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', it, re.S)
        if not m:
            continue
        title = _clean(re.sub(r"<[^>]+>", "", m.group(2)))
        url = m.group(1)
        snip = re.search(r'<p[^>]*>(.*?)</p>', it, re.S)
        snippet = _clean(re.sub(r"<[^>]+>", "", snip.group(1))) if snip else ""
        if title and url:
            results.append(Source(title, url, snippet))
        if len(results) >= num:
            break
    return results


def _search_instant_api(query: str, num: int) -> list:
    """即时答案 JSON 接口（DuckDuckGo）：返回摘要与相关话题，命中面窄。"""
    params = {"q": query, "format": "json", "no_html": "1", "skip_disambig": "1"}
    try:
        resp = requests.get(_API, params=params, headers=HEADERS, timeout=15)
    except Exception:
        return []
    if resp.status_code != 200:
        return []
    try:
        data = resp.json()
    except Exception:
        return []
    results: list[Source] = []
    abstract = (data.get("AbstractText") or "").strip()
    if data.get("AbstractURL") and abstract:
        results.append(Source(data.get("Heading") or query, data["AbstractURL"], abstract))
    for topic in data.get("RelatedTopics", []) or []:
        if not isinstance(topic, dict) or not topic.get("Text"):
            continue
        u = topic.get("FirstURL") or ""
        t = topic.get("Text") or ""
        results.append(Source(t[:60], u, t))
        if len(results) >= num:
            break
    return results


_SPLIT_HINTS = (
    "与", "和", "及", "对", "向", "导致", "引起", "相冲", "相克", "影响",
    "治疗", "治愈", "缓解", "的", "给", "被", "能", "会", "是",
)


def _sub_queries(query: str) -> list:
    """把查询先按连接词切成较短关键词（如"西柚与85种药物相冲"->"西柚"），
    提升检索相关性；切不出多个候选时退回原句。"""
    q = (query or "").strip()
    if len(q) <= 4:
        return [q]
    parts = re.split("|".join(re.escape(h) for h in _SPLIT_HINTS), q)
    cands = [p.strip() for p in parts
             if 2 <= len(p.strip()) <= 8 and not p.strip().isdigit()]
    cands = list(dict.fromkeys(cands))  # 去重保序
    if len(cands) <= 1:
        return [q]
    return cands[:3] + [q]


_WORD_RE = re.compile(r"[一-鿿]+|[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*")

# 中文停用字：相关性命中时不把它们算作内容词
_CN_STOP_CHARS = set("的了是吗呢啊与会能对被在有又和或及把从就都而")
_EN_STOP_WORDS = {"the", "of", "and", "is", "to", "in", "a", "for", "on", "at"}


def _query_words(query: str) -> list:
    """提取查询中的内容词，用于相关性打分。

    中文串按停用字切分成短词（如“地球是太阳系的一颗行星”→“地球/太阳系/一颗行星”），
    英文按空白切分，纯数字与单字助词不计入。
    """
    words = []
    for run in _WORD_RE.findall(query or ""):
        run_l = run.lower()
        if run_l.isascii():
            if run_l.isdigit() or run_l in _EN_STOP_WORDS:
                continue
            words.append(run_l)
        else:
            seg = "".join(" " if ch in _CN_STOP_CHARS else ch for ch in run_l)
            for piece in seg.split():
                if len(piece) >= 2:
                    words.append(piece)
    return list(dict.fromkeys(words))


def _relevance_score(query: str, source: Source) -> float:
    """来源与查询的相关性得分（0~1）：查询内容词命中标题/摘要的比例。

    用于把与断言真正相关的来源排到前面，缓解“词条命中但与原说法无关”的问题。
    """
    words = _query_words(query)
    if not words:
        return 0.0
    blob = f"{source.title} {source.snippet}".lower()
    hits = sum(1 for w in words if w in blob)
    return hits / len(words)


# 查询结果短时缓存：重试/重复核查时不重复打外部接口，也降低被限流概率
_CACHE: dict[str, tuple[float, list]] = {}
_CACHE_TTL_SECONDS = 300
_CACHE_MAX = 200


def search(query: str, num: int = None) -> list:
    """搜索 query，返回最多 num 条 Source，多源合并去重后按相关性排序。

    检索链（beta：多源交叉核实）：
    1. 主源 DuckDuckGo 网页搜索（整句查询，任意说法都有结果）；
    2. 副源 即时答案 / 可配置 JSON 接口（整句，补充百科类权威词条）；
    3. Bing 短关键词（≤10 字，补实体词条；长句会被 Bing 降级故不用）。
    结果按“命中查询内容词的比例”排序，与断言真正相关的来源排前面。
    """
    num = num or config.SEARCH_RESULTS_PER_CLAIM
    cache_key = f"{query}|{num}"
    now = time.time()
    hit = _CACHE.get(cache_key)
    if hit and now - hit[0] < _CACHE_TTL_SECONDS:
        return hit[1]

    merged: list[Source] = []
    seen: set[str] = set()

    def add(rs):
        for s in rs:
            if s.url and s.url not in seen:
                seen.add(s.url)
                merged.append(s)

    # 1) 主源：DDG 网页搜索
    add(_search_ddg_html(query, num))

    # 2) 副源：JSON 接口（百科类 list 接口 或 DDG 即时答案）
    #    百科接口对长句匹配差，先整句、再用内容词短查询补直接相关的词条
    if len(merged) < num * 2:
        if _RESULT_BASE:
            words = [w for w in _query_words(query) if len(w) <= 10 and w != query][:3]
            for w in [query] + words:
                add(_search_list_api(w, num))
                if len(merged) >= num * 2:
                    break
        else:
            add(_search_instant_api(query, num))

    # 3) 补充：Bing 短关键词（用停用字切分出的内容词，避免长句被 Bing 降级）
    if len(merged) < num * 2:
        for word in _query_words(query):
            if len(word) > 10 or word == query:
                continue
            add(_search_bing(word, num))
            if len(merged) >= num * 2:
                break

    merged.sort(key=lambda s: _relevance_score(query, s), reverse=True)
    result = merged[:num]

    if len(_CACHE) >= _CACHE_MAX:
        _CACHE.clear()
    _CACHE[cache_key] = (time.time(), result)
    return result


def search_assertion(assertion: str) -> dict:
    """对一条断言检索，返回 {query, sources}。"""
    results = search(assertion)
    return {
        "query": assertion,
        "sources": [r.to_dict() for r in results],
    }
