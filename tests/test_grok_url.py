from urllib.parse import urlparse

from callprep.grok_client import API_URL, MODEL


def test_grok_api_url_host_is_api_x_ai():
    parsed = urlparse(API_URL)
    assert parsed.scheme == "https"
    assert parsed.hostname == "api.x.ai"
    assert API_URL == "https://api.x.ai/v1/responses"
    assert MODEL == "grok-4.7"
