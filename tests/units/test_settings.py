import pytest

import canarytokens
from canarytokens.settings import FrontendSettings, SwitchboardSettings


def test_frontend_settings_parse_comma_separated_environment_values(monkeypatch):
    monkeypatch.setenv("CANARY_PUBLIC_IP", "127.0.0.1")
    monkeypatch.setenv("CANARY_DOMAINS", "one.example,two.example")
    monkeypatch.setenv("CANARY_NXDOMAINS", "nx-one.example,nx-two.example")
    monkeypatch.setenv(
        "CANARY_MCP_SERVER_URLS", "https://one.example,https://two.example"
    )
    monkeypatch.setenv(
        "CANARY_DEFAULT_GUARDRAIL_TRIGGERS", "first trigger, , second trigger"
    )

    settings = FrontendSettings(_env_file=None)

    assert settings.DOMAINS == ["one.example", "two.example"]
    assert settings.NXDOMAINS == ["nx-one.example", "nx-two.example"]
    assert settings.MCP_SERVER_URLS == [
        "https://one.example",
        "https://two.example",
    ]
    assert settings.DEFAULT_GUARDRAIL_TRIGGERS == ["first trigger", "second trigger"]


def _switchboard_settings() -> SwitchboardSettings:
    return SwitchboardSettings(
        PUBLIC_DOMAIN="127.0.0.1",
        WG_PRIVATE_KEY_SEED="vk/GD+frlhve/hDTTSUvqpQ/WsQtioKAri0Rt5mg7dw=",
        _env_file=None,
    )


def test_switchboard_settings_read_mailkube_api_key(monkeypatch):
    monkeypatch.delenv("CANARY_MAILKUBE_API_KEY", raising=False)
    assert _switchboard_settings().MAILKUBE_API_KEY is None

    monkeypatch.setenv("CANARY_MAILKUBE_API_KEY", "test-mailkube-api-key")
    api_key = _switchboard_settings().MAILKUBE_API_KEY
    assert api_key.get_secret_value() == "test-mailkube-api-key"


@pytest.mark.parametrize(
    "value,expected",
    [
        (None, f"canarytokens/{canarytokens.__version__}"),
        ("my-fork/1.0", "my-fork/1.0"),
        ("", ""),
    ],
)
def test_switchboard_settings_mailkube_user_agent_suffix(monkeypatch, value, expected):
    monkeypatch.delenv("CANARY_MAILKUBE_USER_AGENT_SUFFIX", raising=False)
    if value is not None:
        monkeypatch.setenv("CANARY_MAILKUBE_USER_AGENT_SUFFIX", value)

    assert _switchboard_settings().MAILKUBE_USER_AGENT_SUFFIX == expected
