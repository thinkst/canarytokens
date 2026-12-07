from tests.utils import webhook_site_api_headers


def test_api_headers_omits_authentication_without_api_key(monkeypatch):
    monkeypatch.delenv("WEBHOOK_SITE_API_KEY", raising=False)

    assert webhook_site_api_headers() == {}


def test_api_headers_uses_configured_api_key(monkeypatch):
    monkeypatch.setenv("WEBHOOK_SITE_API_KEY", "test-api-key")

    assert webhook_site_api_headers() == {"Api-Key": "test-api-key"}
