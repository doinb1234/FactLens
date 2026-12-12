"""现实影响模块单元测试：防编造清洗（来源核对）、去重、截断、空结果兜底。"""

from app import impact
from app.impact import EMPTY_NOTICE, _allowed_url, _clean_event, _clean_impact, _norm, _source_map, build


REAL_SOURCES = [
    {"title": "核污染水相关报道", "url": "https://news.cctv.com/2023/08/24/xxx.shtml", "snippet": "s"},
    {"title": "抢盐风波回顾", "url": "https://baike.example.com/yan", "snippet": "s"},
]


# ---------- 链接归一化与来源核对 ----------

def test_norm_strips_protocol_www_query_fragment():
    assert _norm("https://www.Example.com/a?x=1#frag") == "example.com/a"
    assert _norm("HTTP://News.CCTV.com/b/") == "news.cctv.com/b"
    assert _norm("") == ""


def test_allowed_url_exact_and_prefix_match():
    sm = _source_map(REAL_SOURCES)
    src = _allowed_url("https://baike.example.com/yan", sm)
    assert src and src["title"] == "抢盐风波回顾"
    # 前缀匹配：模型可能漏写路径尾部
    src2 = _allowed_url("https://baike.example.com/yan/extra", sm)
    assert src2 and src2["title"] == "抢盐风波回顾"
    assert _allowed_url("https://invented.example.com/fake", sm) is None
    assert _allowed_url("", sm) is None


# ---------- 事件清洗：对不上本次检索来源的一律丢弃 ----------

def test_clean_event_drops_unverifiable_source():
    item = {"name": "编造事件", "time": "2020年", "source_url": "https://invented.example.com/fake"}
    assert _clean_event(item, _source_map(REAL_SOURCES)) is None


def test_clean_event_keeps_verified_event_and_both_field_sets():
    item = {
        "name": "抢盐风波",
        "time": "2023年8月",
        "process": "日本排放核污染水后部分地区出现抢盐。",
        "impact": "食盐销量短期上升。",
        "relevance": "与该说法直接相关",
        "source_url": "https://baike.example.com/yan",
    }
    out = _clean_event(item, _source_map(REAL_SOURCES))
    assert out is not None
    assert out["name"] == out["title"] == "抢盐风波"
    assert out["time"] == out["date"] == "2023年8月"
    assert out["process"] == out["description"]
    assert out["relevance"] == out["relation"]
    assert out["sources"] == [{"title": "抢盐风波回顾", "url": "https://baike.example.com/yan"}]


def test_clean_event_requires_name():
    assert _clean_event({"source_url": "https://baike.example.com/yan"}, _source_map(REAL_SOURCES)) is None


# ---------- 潜在影响：允许无来源，但必须标注推测 ----------

def test_clean_impact_requires_title_and_detail():
    assert _clean_impact({"title": "只有标题"}, _source_map(REAL_SOURCES)) is None
    assert _clean_impact({"detail": "只有说明"}, _source_map(REAL_SOURCES)) is None


def test_clean_impact_kind_is_speculation():
    out = _clean_impact({"title": "恐慌性购买", "detail": "可能出现集中抢购食盐。"}, _source_map(REAL_SOURCES))
    assert out["kind"] == "推测"
    assert out["detail"] == out["description"]
    assert "source_url" not in out


# ---------- build()：整体组装 ----------

def test_build_no_judgment_returns_empty_with_notice():
    out = build("某说法", None, REAL_SOURCES, used_llm=True)
    assert out["historical_events"] == []
    assert out["potential_impacts"] == []
    assert out["notice"] == EMPTY_NOTICE


def test_build_drops_all_events_when_none_verifiable():
    judgment = {"impact_analysis": {
        "historical_events": [
            {"name": "编造事件A", "time": "2020年", "source_url": "https://invented.example.com/1"},
            {"name": "编造事件B", "time": "2021年", "source_url": "https://invented.example.com/2"},
        ],
        "potential_impacts": [],
    }}
    out = build("某说法", judgment, REAL_SOURCES, used_llm=True)
    assert out["historical_events"] == []
    assert out["notice"] == EMPTY_NOTICE


def test_build_dedups_events_by_name():
    event = {"name": "抢盐风波", "time": "2023年8月", "source_url": "https://baike.example.com/yan"}
    judgment = {"impact_analysis": {"historical_events": [event, event], "potential_impacts": []}}
    out = build("某说法", judgment, REAL_SOURCES, used_llm=True)
    assert len(out["historical_events"]) == 1


def test_build_caps_events_and_impacts():
    judgment = {"impact_analysis": {
        "historical_events": [
            {"name": f"事件{i}", "time": f"{i}月", "source_url": "https://baike.example.com/yan"}
            for i in range(10)
        ],
        "potential_impacts": [
            {"title": f"影响{i}", "detail": f"说明{i}"} for i in range(10)
        ],
    }}
    out = build("某说法", judgment, REAL_SOURCES, used_llm=True)
    assert len(out["historical_events"]) == 3
    assert len(out["potential_impacts"]) == 3


def test_build_notice_when_no_llm():
    judgment = {"impact_analysis": {
        "historical_events": [
            {"name": "抢盐风波", "time": "2023年8月", "source_url": "https://baike.example.com/yan"}
        ],
        "potential_impacts": [],
    }}
    out = build("某说法", judgment, REAL_SOURCES, used_llm=False)
    assert "未启用大模型" in out["notice"]


def test_build_truncates_long_text():
    long_text = "很" * 500
    judgment = {"impact_analysis": {
        "historical_events": [
            {"name": "抢盐风波", "time": "2023年8月", "process": long_text, "source_url": "https://baike.example.com/yan"}
        ],
        "potential_impacts": [],
    }}
    out = build("某说法", judgment, REAL_SOURCES, used_llm=True)
    assert len(out["historical_events"][0]["process"]) <= impact._MAX_TEXT
