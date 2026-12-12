"""智能体编排单元测试：断言拆解、保守判定规则、完整核查流程（无 LLM 降级路径）。"""

import re

import pytest

from app import agent
from app.agent import TYPE_MAP, _clean_claims, _dedup_sources, _judge_no_llm, check


# ---------- 结论映射 ----------

def test_type_map_covers_four_conclusions():
    assert TYPE_MAP == {
        "确认属实": "true",
        "确认不实": "false",
        "部分属实": "partial",
        "暂无法核实": "unknown",
    }


# ---------- 断言拆解 ----------

def test_clean_claims_splits_and_filters():
    claims = _clean_claims("今天天气不错。适合出门散步！太短。")
    assert claims == ["今天天气不错", "适合出门散步"]


def test_clean_claims_caps_at_three():
    text = "。" .join([f"这是第{i}条比较长的断言内容" for i in range(6)])
    assert len(_clean_claims(text)) == 3


def test_clean_claims_empty_fallback():
    assert _clean_claims("   ") == []


# ---------- 无 LLM 的保守判定 ----------

def _mk_sources(*items):
    out = []
    for i, (title, snippet, domain) in enumerate(items):
        out.append({"title": title, "url": f"https://{domain}/page{i}", "snippet": snippet, "domain": domain})
    return out


CLAIM = "紫菜是塑料做的"


def test_judge_no_llm_no_relevant_sources_is_unknown():
    ce = [{"claim": CLAIM, "sources": _mk_sources(
        ("流浪地球2 电影资讯", "科幻电影票房", "ent.example.com"),
    )}]
    out = _judge_no_llm(CLAIM, ce)
    assert out["conclusion"] == "暂无法核实"
    assert "相关 0 条" in out["summary"]


def test_judge_no_llm_authority_support_is_true():
    ce = [{"claim": CLAIM, "sources": _mk_sources(
        ("紫菜塑料做 官方证实属实", "官方证实该说法属实，确认无误", "www.cctv.com"),
        ("紫菜塑料做 权威确认属实", "确认属实，证实相关说法", "news.people.com.cn"),
    )}]
    out = _judge_no_llm(CLAIM, ce)
    assert out["conclusion"] == "确认属实"


def test_judge_no_llm_authority_against_is_false():
    ce = [{"claim": CLAIM, "sources": _mk_sources(
        ("紫菜塑料做 辟谣：不实", "该说法不实，系谣言", "www.gov.cn"),
        ("紫菜塑料做 澄清为假", "多部门澄清该说法为假，予以否认", "www.xinhuanet.com"),
    )}]
    out = _judge_no_llm(CLAIM, ce)
    assert out["conclusion"] == "确认不实"


def test_judge_no_llm_single_word_claim_can_match():
    # alpha 遗留缺陷：没有内部标点的断言切不出多个词，旧逻辑要求命中 2 词
    # 导致永远判为“不相关”；修复后单个内容词命中即可算相关
    ce = [{"claim": "紫菜塑料做", "sources": _mk_sources(
        ("紫菜塑料做 官方证实属实", "官方证实该说法属实", "www.cctv.com"),
    )}]
    out = _judge_no_llm("紫菜塑料做", ce)
    assert "相关 1 条" in out["summary"]


def test_judge_no_llm_relevant_but_ambiguous_is_unknown():
    ce = [{"claim": CLAIM, "sources": _mk_sources(
        ("紫菜塑料做 网友讨论", "网友讨论紫菜是否是塑料做的问题", "bbs.example.com"),
    )}]
    out = _judge_no_llm(CLAIM, ce)
    assert out["conclusion"] == "暂无法核实"
    assert "未配置大模型" in out["summary"]


# ---------- 来源去重 ----------

def test_dedup_sources_by_url():
    sources = [
        {"url": "https://a.example.com/1", "title": "A"},
        {"url": "https://a.example.com/1", "title": "A 重复"},
        {"url": "https://b.example.com/2", "title": "B"},
        {"title": "无链接"},  # 没有链接的来源不会被保留
    ]
    out = _dedup_sources(sources)
    assert [s["title"] for s in out] == ["A", "B"]


# ---------- 完整核查流程（降级路径） ----------

def test_check_full_flow_without_llm(monkeypatch):
    monkeypatch.setattr(agent.llm, "available", lambda: False)
    monkeypatch.setattr(agent.searcher, "search_assertion",
                        lambda claim: {"query": claim, "sources": []})

    out = check("今天天气不错。适合出门散步。")
    assert out["conclusion"] == "暂无法核实"
    assert out["conclusion_type"] == "unknown"
    assert out["used_llm"] is False
    assert len(out["claims"]) == 2
    assert out["sources"] == []
    assert re.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$", out["checked_at"])
    for key in ("summary", "reason", "support", "against", "uncertainties"):
        assert key in out
    assert set(out["impact_analysis"]) == {"historical_events", "potential_impacts", "notice"}


def test_check_rejects_empty_text():
    with pytest.raises(ValueError):
        check("   ")


def test_check_dedups_sources_across_claims(monkeypatch):
    monkeypatch.setattr(agent.llm, "available", lambda: False)

    def fake_search(claim):
        return {"query": claim, "sources": [
            {"title": "重复来源", "url": "https://same.example.com/1", "snippet": "s", "domain": "same.example.com"},
        ]}

    monkeypatch.setattr(agent.searcher, "search_assertion", fake_search)
    out = check("第一句话内容。第二句话内容。")
    assert len(out["claims"]) == 2
    assert len(out["sources"]) == 1  # 跨断言按 URL 去重
