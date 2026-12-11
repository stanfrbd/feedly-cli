import pytest

from feedly_cli.api.url_validation import validate_url
from feedly_cli.errors import FeedlyError

VALID_URLS = [
    "https://example.test/article?utm_source=mail&id=42",
    "https://example.test/article?id=42&id=43&blank=&flag",
    "https://example.test/article?b=2&a=1",
    "https://example.test/article?",
    "https://example.test/article#section",
    "https://example.test/article#",
    "https://example.test/a%2Fb?value=%26%3D%23",
    "https://example.test/%7euser",
    "https://example.test/Caf\u00e9",
    "https://b\u00fccher.example/article",
    "https://xn--bcher-kva.example/article",
    "HTTPS://EXAMPLE.TEST:443/Article/",
    "http://example.test:80/",
    "https://[2001:db8::1]:443/article",
    "https://127.0.0.1/article",
]

INVALID_URLS = [
    "",
    "/article",
    "//example.test/article",
    "example.test/article",
    "file:///article",
    "ftp://example.test/article",
    "mailto:user@example.test",
    "javascript:alert(1)",
    "https:///article",
    "https://",
    "https://user:password@example.test/article",
    "https://user@example.test/",
    " https://example.test/",
    "https://example.test/a b",
    "https://example.test/\n",
    "https://example.test/\x00",
    "https://example.test/\u202e",
    "https://example.test/%",
    "https://example.test/%GG",
    "https://example.test:bad/",
    "https://example.test:65536/",
    "https://example.test:0/",
    "https://example.test:/",
    "https://[bad]/",
    "https://[::1",
    "https://bad..host/",
    "https://-bad.test/",
    "https://example.test\\evil",
    "https://example.test/<script>",
    "https://example.test/\ud800",
    "https://%65xample.test/",
    "https://[fe80::1%25zone]/",
    "https://[::1]evil/",
    "https://999.999.999.999/article",
    "https://example.test/article?array[]=x",
]


@pytest.mark.parametrize("url", VALID_URLS)
def test_valid_url_spelling_is_preserved(url):
    validate_url(url)


@pytest.mark.parametrize("url", INVALID_URLS)
def test_invalid_url_raises_generic_error_without_echoing_input(url):
    with pytest.raises(FeedlyError) as caught:
        validate_url(url)
    assert caught.value.code == "bad_request"
    assert "password" not in str(caught.value) and "<script>" not in str(caught.value)


@pytest.mark.parametrize("url", INVALID_URLS)
def test_invalid_import_url_fails_before_request(client, api_http, url):
    with pytest.raises(FeedlyError):
        client.import_url_to_board("enterprise/example/tag/board", url)
    assert not api_http.calls
