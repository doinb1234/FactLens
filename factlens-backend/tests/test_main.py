"""API 接口单元测试：健康检查、输入校验、成功路径与异常兜底。"""

from fastapi.testclient import TestClient

from app import main
from app.main import app

client = TestClient(app)


def test_health_ok(monkeypatch):
    monkeypatch.setattr(main.agent.llm, "available", lambda: True)
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["used_llm"] is True
    assert isinstance(data["model"], str)


def test_check_rejects_empty_text():
    resp = client.post("/api/check", json={"text": "   "})
    assert resp.status_code == 400
    assert "不能为空" in resp.json()["detail"]


def test_check_rejects_missing_text():
    resp = client.post("/api/check", json={})
    assert resp.status_code == 422  # pydantic 校验


def test_check_rejects_too_long_text():
    resp = client.post("/api/check", json={"text": "长" * 2001})
    assert resp.status_code == 400
    assert "2000" in resp.json()["detail"]


def test_check_success(monkeypatch):
    fake_report = {
        "conclusion": "确认属实",
        "conclusion_type": "true",
        "summary": "s",
        "reason": "r",
        "support": [], "against": [], "uncertainties": [],
        "claims": [], "sources": [],
        "checked_at": "2026-12-12 10:00",
        "used_llm": True,
        "impact_analysis": {"historical_events": [], "potential_impacts": [], "notice": ""},
    }
    monkeypatch.setattr(main.agent, "check", lambda text: fake_report)
    resp = client.post("/api/check", json={"text": "地球是太阳系的一颗行星"})
    assert resp.status_code == 200
    assert resp.json()["conclusion_type"] == "true"


def test_check_internal_error_returns_500(monkeypatch):
    def boom(text):
        raise RuntimeError("搜索源不可用")

    monkeypatch.setattr(main.agent, "check", boom)
    resp = client.post("/api/check", json={"text": "任意内容"})
    assert resp.status_code == 500
    assert "搜索源不可用" in resp.json()["detail"]
