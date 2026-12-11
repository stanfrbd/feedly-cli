import json

import pytest

from feedly_cli import cli
from feedly_cli.errors import FeedlyError

URL = "https://example.test/article"
BOARD_ID = "enterprise/example/tag/board"


def test_resolve_url_warns_when_board_variable_is_missing_before_auth(monkeypatch, capsys):
    monkeypatch.delenv("FEEDLY_RESOLVE_URL_BOARD_ID", raising=False)
    monkeypatch.delenv("FEEDLY_TOKEN", raising=False)
    monkeypatch.setattr(
        cli.app,
        "create_client",
        lambda: pytest.fail("client creation should not run when the board ID is missing"),
    )

    code = cli.main(["--json", "articles", "resolve-url", URL])
    captured = capsys.readouterr()

    assert code == 2 and not captured.out
    assert "FEEDLY_RESOLVE_URL_BOARD_ID is not set" in json.loads(captured.err)["error"]["message"]


def test_resolve_url_imports_to_configured_board(monkeypatch, run_cli, client):
    value = {
        "entryId": "entry",
        "url": URL,
        "boardId": BOARD_ID,
        "method": "board_import",
    }
    client.import_url_to_board.return_value = value
    monkeypatch.setenv("FEEDLY_RESOLVE_URL_BOARD_ID", BOARD_ID)

    code, out, err = run_cli(["articles", "resolve-url", URL])

    assert code == 0 and not err and json.loads(out) == value
    client.import_url_to_board.assert_called_once_with(BOARD_ID, URL)


@pytest.mark.parametrize(
    "legacy_option", ["--source-stream", "--stream-id", "--count", "--max-pages", "--continuation"]
)
def test_resolve_url_no_longer_accepts_scan_options(run_cli, client, legacy_option):
    code, out, err = run_cli(["articles", "resolve-url", URL, legacy_option, "x"])
    assert code == 2 and not out
    assert "unrecognized arguments" in json.loads(err)["error"]["message"]
    client.import_url_to_board.assert_not_called()


def test_resolve_url_import_error_is_reported(monkeypatch, run_cli, client):
    monkeypatch.setenv("FEEDLY_RESOLVE_URL_BOARD_ID", BOARD_ID)
    client.import_url_to_board.side_effect = FeedlyError(
        "permission_denied",
        "The API token does not have permission for this operation.",
        status=403,
    )
    code, out, err = run_cli(["articles", "resolve-url", URL])
    assert code == 3 and not out
    error = json.loads(err)["error"]
    assert error["code"] == "permission_denied"
    assert error["category"] == "permission"


@pytest.mark.parametrize("json_mode", [False, True])
@pytest.mark.parametrize(
    "url",
    [
        "https://user:password@example.test/",
        "ftp://example.test/article",
        "https://example.test/%ZZ",
        "https://example.test/\n",
    ],
)
def test_unsafe_urls_rejected_before_auth(monkeypatch, capsys, client, url, json_mode):
    monkeypatch.setenv("FEEDLY_RESOLVE_URL_BOARD_ID", BOARD_ID)
    if json_mode:
        code = cli.main(["--json", "articles", "resolve-url", url])
        captured = capsys.readouterr()
        out, err = captured.out, captured.err
    else:
        monkeypatch.setattr(cli.app, "create_client", lambda: client)
        code = cli.main(["articles", "resolve-url", url])
        captured = capsys.readouterr()
        out, err = captured.out, captured.err
    assert code == 2 and not out
    assert "password" not in err and url not in err
    client.import_url_to_board.assert_not_called()
