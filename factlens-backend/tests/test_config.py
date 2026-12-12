"""配置模块单元测试：.env 解析、环境变量优先级、默认值。"""

import os

from app import config as cfg
from app.config import Config, _load_dotenv


def test_load_dotenv_reads_key_values_and_skips_comments(tmp_path, monkeypatch):
    # 用不会与真实 .env 冲突的键名
    monkeypatch.delenv("TEST_LLM_KEY", raising=False)
    monkeypatch.delenv("TEST_MODEL", raising=False)
    monkeypatch.delenv("TEST_EMPTY", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text(
        "# 注释行\n"
        "TEST_LLM_KEY=abc123\n"
        'TEST_MODEL="glm-4.7-flash"\n'
        "TEST_EMPTY=\n"
        "NO_EQUALS_LINE\n",
        encoding="utf-8",
    )
    _load_dotenv(env_file)
    assert os.environ["TEST_LLM_KEY"] == "abc123"
    assert os.environ["TEST_MODEL"] == "glm-4.7-flash"
    assert os.environ.get("TEST_EMPTY") == ""
    assert "NO_EQUALS_LINE" not in os.environ


def test_load_dotenv_does_not_override_existing_env(tmp_path, monkeypatch):
    monkeypatch.setenv("TEST_LLM_KEY", "from-real-env")
    env_file = tmp_path / ".env"
    env_file.write_text("TEST_LLM_KEY=from-file\n", encoding="utf-8")
    _load_dotenv(env_file)
    assert os.environ["TEST_LLM_KEY"] == "from-real-env"


def test_config_defaults(monkeypatch):
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    monkeypatch.delenv("SEARCH_RESULTS_PER_CLAIM", raising=False)
    c = Config()
    assert c.LLM_MODEL == "glm-4.7-flash"
    assert c.LLM_BASE_URL == "https://open.bigmodel.cn/api/paas/v4"
    assert c.SEARCH_RESULTS_PER_CLAIM == 4
    assert c.HOST == "0.0.0.0"
    assert c.PORT == 8000


def test_config_reads_env_overrides(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "deepseek-chat")
    monkeypatch.setenv("SEARCH_RESULTS_PER_CLAIM", "6")
    c = Config()
    assert c.LLM_MODEL == "deepseek-chat"
    assert c.SEARCH_RESULTS_PER_CLAIM == 6


def test_config_module_level_singleton_exists():
    assert isinstance(cfg.config, Config)
