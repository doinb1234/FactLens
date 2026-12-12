"""检索模块单元测试：来源解析、查询切分、相关性打分、搜索合并去重排序。"""

import pytest

from app import searcher
from app.searcher import (
    Source,
    _clean,
    _domain_of,
    _query_words,
    _relevance_score,
    _sub_queries,
    search,
    search_assertion,
)


# ---------- Source ----------

def test_source_to_dict_and_default_domain():
    s = Source("标题", "https://www.example.com/a", "摘要")
    d = s.to_dict()
    assert d == {"title": "标题", "url": "https://www.example.com/a", "snippet": "摘要", "domain": "example.com"}


def test_source_keeps_explicit_domain():
    s = Source("t", "u", "s", domain="x.com")
    assert s.domain == "x.com"


# ---------- 工具函数 ----------

@pytest.mark.parametrize("url,expected", [
    ("https://www.gov.cn/x", "gov.cn"),
    ("http://news.people.com.cn/a.html", "news.people.com.cn"),
    ("not-a-url", ""),
    ("", ""),
])
def test_domain_of(url, expected):
    assert _domain_of(url) == expected


def test_clean_strips_html_and_whitespace():
    assert _clean(" <b>标题</b>\n  正文 ") == "标题 正文"


def test_sub_queries_short_query_returns_as_is():
    assert _sub_queries("紫菜") == ["紫菜"]
    assert _sub_queries("   ") == [""]


def test_sub_queries_splits_on_connectives():
    subs = _sub_queries("西柚与85种药物相冲")
    assert "西柚" in subs
    assert subs[-1] == "西柚与85种药物相冲"  # 原句兜底在最后
    assert len(subs) <= 4


@pytest.mark.parametrize("query,expected_words", [
    ("地球是太阳系的一颗行星", ["地球", "太阳系", "一颗行星"]),
    ("吃胡萝卜对眼睛好", ["吃胡萝卜", "眼睛好"]),
    ("喝八杯水能预防感冒吗", ["喝八杯水", "预防感冒"]),
    ("COVID-19 vaccine safety", ["covid-19", "vaccine", "safety"]),
    ("2024 年", []),
])
def test_query_words(query, expected_words):
    assert _query_words(query) == expected_words


def test_relevance_score_orders_relevant_first():
    q = "地球是太阳系的一颗行星"
    relevant = Source("地球", "https://baike.example.com/earth", "地球是太阳系的一颗行星。")
    movie = Source("流浪地球2", "https://example.com/movie", "科幻电影流浪地球2上映。")
    assert _relevance_score(q, relevant) > _relevance_score(q, movie)
    assert 0 <= _relevance_score(q, movie) <= 1


# ---------- Bing 网页搜索解析 ----------

BING_HTML = '''<html><body><ol id="b_results">
<li class="b_algo"><h2><a href="https://baike.baidu.com/item/%E7%B4%AB%E8%8F%9C/2873605">紫菜（植物）_百度百科</a></h2>
<p>紫菜是一种海藻，富含碘。</p></li>
<li class="b_algo"><h2><a href="https://example.com/news">塑料紫菜辟谣报道</a></h2>
<p>官方辟谣塑料紫菜说法不实。</p></li>
<li class="b_algo"><h2><a href="https://example.com/movie">紫菜美食推荐</a></h2>
<p>家常紫菜做法大全。</p></li>
</ol></body></html>'''


class _FakeHtmlResp:
    status_code = 200
    text = ""

    def __init__(self, text):
        self.text = text


def test_search_bing_parses_results(monkeypatch):
    monkeypatch.setattr(searcher.requests, "get", lambda *a, **kw: _FakeHtmlResp(BING_HTML))
    rs = searcher._search_bing("紫菜", 5)
    assert len(rs) == 3
    assert rs[0].title == "紫菜（植物）_百度百科"
    assert rs[0].url.startswith("https://baike.baidu.com")
    assert rs[1].domain == "example.com"
    assert rs[1].snippet.startswith("官方辟谣")


def test_search_bing_handles_network_error(monkeypatch):
    def boom(*a, **kw):
        raise RuntimeError("network down")

    monkeypatch.setattr(searcher.requests, "get", boom)
    assert searcher._search_bing("任意查询", 4) == []


def test_search_orders_relevant_first_with_bing(monkeypatch):
    html = '''<html><body>
<li class="b_algo"><h2><a href="https://baike.example.com/zicai">紫菜的营养价值</a></h2>
<p>紫菜富含碘。</p></li>
<li class="b_algo"><h2><a href="https://news.example.com/piyao">塑料做的紫菜是谣言 官方辟谣</a></h2>
<p>官方辟谣称塑料做的紫菜说法不实。</p></li>
</body></html>'''
    monkeypatch.setattr(searcher, "_RESULT_BASE", "")
    monkeypatch.setattr(searcher.requests, "post", lambda *a, **kw: _FakePostResp(""))
    monkeypatch.setattr(searcher.requests, "get", lambda *a, **kw: _FakeHtmlResp(html))
    rs = search("紫菜是塑料做的吗", num=2)
    assert len(rs) == 2
    # 同时命中“紫菜”“塑料做”的辟谣报道应排在只命中“紫菜”的营养词条前面
    assert "辟谣" in rs[0].title


# ---------- search() 合并、去重、排序 ----------

class _FakeResp:
    status_code = 200
    text = ""

    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload


class _FakePostResp:
    status_code = 200

    def __init__(self, text=""):
        self.text = text


def _patch_http(monkeypatch, get_payload=None, post_html=""):
    """同时挡掉 requests.get / requests.post，隔离全部外部网络。"""
    monkeypatch.setattr(searcher, "_RESULT_BASE", "")
    monkeypatch.setattr(searcher.requests, "get", lambda *a, **kw: _FakeResp(get_payload or {}))
    monkeypatch.setattr(searcher.requests, "post", lambda *a, **kw: _FakePostResp(post_html))


DDG_HTML = '''<html><body>
<a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fnews.example.com%2Fpiyao">双黄连口服液辟谣报道</a>
<a class="result__snippet">官方辟谣：双黄连口服液不能预防新冠。</a>
<a rel="nofollow" class="result__a" href="https://zh.wikipedia.org/wiki/%E5%8F%8C%E9%BB%84%E8%BF%9E">双黄连口服液 - 维基百科</a>
<a class="result__snippet">双黄连口服液是一种中成药…</a>
</body></html>'''


def test_search_ddg_html_parses_results(monkeypatch):
    monkeypatch.setattr(searcher.requests, "post", lambda *a, **kw: _FakePostResp(DDG_HTML))
    rs = searcher._search_ddg_html("双黄连口服液", 5)
    assert len(rs) == 2
    assert rs[0].url == "https://news.example.com/piyao"  # 重定向链接被还原为真实地址
    assert rs[0].snippet.startswith("官方辟谣")
    assert rs[1].domain == "zh.wikipedia.org"
    assert rs[1].title == "双黄连口服液 - 维基百科"


def test_search_ddg_html_handles_network_error(monkeypatch):
    def boom(*a, **kw):
        raise RuntimeError("network down")

    monkeypatch.setattr(searcher.requests, "post", boom)
    assert searcher._search_ddg_html("任意查询", 4) == []


def test_search_prefers_ddg_html_and_dedups(monkeypatch):
    # 主源（DDG html）有结果时直接使用，副源结果按 URL 去重
    get_payload = {"AbstractText": "摘要", "AbstractURL": "https://news.example.com/piyao",
                   "Heading": "双黄连", "RelatedTopics": [
                       {"Text": "双黄连口服液 科普", "FirstURL": "https://baike.example.com/shl"}]}
    _patch_http(monkeypatch, get_payload=get_payload, post_html=DDG_HTML)
    rs = search("双黄连口服液", num=4)
    urls = [r.url for r in rs]
    assert len(urls) == len(set(urls))
    assert "https://news.example.com/piyao" in urls  # 主源结果保留
    assert "https://baike.example.com/shl" in urls  # 副源补充


DDG_PAYLOAD = {
    "AbstractText": "地球是太阳系的一颗行星。",
    "AbstractURL": "https://baike.example.com/earth",
    "Heading": "地球",
    "RelatedTopics": [
        {"Text": "地球 - 太阳系由内到外第三颗行星", "FirstURL": "https://example.com/planet"},
        {"Text": "流浪地球2 - 中国科幻电影", "FirstURL": "https://example.com/movie"},
    ],
}


def test_search_dedups_limits_and_orders_by_relevance(monkeypatch):
    _patch_http(monkeypatch, get_payload=DDG_PAYLOAD, post_html="")

    results = search("地球是太阳系的一颗行星", num=3)
    assert len(results) == 3
    urls = [r.url for r in results]
    assert len(urls) == len(set(urls))  # 按 URL 去重
    # 相关性更高的“地球/行星”词条应排在“流浪地球2”前面
    assert results[0].url in ("https://baike.example.com/earth", "https://example.com/planet")
    assert results[-1].url == "https://example.com/movie"


def test_search_empty_result_returns_empty_list(monkeypatch):
    _patch_http(monkeypatch)
    assert search("不存在的查询xyz", num=4) == []


def test_search_handles_request_error(monkeypatch):
    def boom(*a, **kw):
        raise RuntimeError("network down")

    monkeypatch.setattr(searcher.requests, "get", boom)
    monkeypatch.setattr(searcher.requests, "post", boom)
    assert search("任意查询", num=4) == []


def test_search_assertion_shape(monkeypatch):
    _patch_http(monkeypatch, get_payload=DDG_PAYLOAD)
    out = search_assertion("地球是太阳系的一颗行星")
    assert out["query"] == "地球是太阳系的一颗行星"
    assert isinstance(out["sources"], list)
    assert all({"title", "url", "snippet", "domain"} <= set(s) for s in out["sources"])


def test_search_list_api_uses_word_queries(monkeypatch):
    # 百科 list 接口：整句命中差时，用内容词短查询补直接相关词条
    seen_queries = []

    def fake_get(url, params=None, **kw):
        seen_queries.append(params.get("srsearch"))
        return _FakeResp({"query": {"search": [
            {"title": f"结果-{params.get('srsearch')}", "snippet": "s"},
        ]}})

    monkeypatch.setattr(searcher, "_RESULT_BASE", "https://example.com/wiki/")
    monkeypatch.setattr(searcher.requests, "get", fake_get)
    monkeypatch.setattr(searcher.requests, "post", lambda *a, **kw: _FakePostResp(""))

    rs = search("双黄连口服液可以预防或治疗新冠病毒感染吗", num=3)
    assert len(rs) >= 1
    assert any("双黄连口服液" in q for q in seen_queries)  # 短词查询被发起
    urls = [r.url for r in rs]
    assert len(urls) == len(set(urls))
