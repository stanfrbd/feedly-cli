"""Article retrieval and stream-reading commands."""

from __future__ import annotations

import argparse
import os
from typing import Any

from ..cli.arguments import http_url, positive_int
from ..client import FeedlyClient
from ..errors import FeedlyError


def _get_article(args: argparse.Namespace, client: FeedlyClient) -> Any:
    return client.entry(args.id)


def _resolve_board_id() -> str:
    board_id = os.environ.get("FEEDLY_RESOLVE_URL_BOARD_ID", "").strip()
    if not board_id:
        raise FeedlyError("configuration_error", "FEEDLY_RESOLVE_URL_BOARD_ID is not set.")
    return board_id


def _validate_resolve_url(args: argparse.Namespace) -> None:
    del args
    _resolve_board_id()


def _resolve_url(args: argparse.Namespace, client: FeedlyClient) -> Any:
    return client.import_url_to_board(_resolve_board_id(), args.url)


def _read_stream(args: argparse.Namespace, client: FeedlyClient) -> Any:
    return client.stream_contents(
        args.id,
        count=args.count,
        continuation=args.continuation,
        unread_only=args.unread_only,
    )


def register(commands: argparse._SubParsersAction) -> None:
    articles = commands.add_parser("articles", help="retrieve articles or resolve publisher URLs")
    article_actions = articles.add_subparsers(
        dest="articles_command", required=True, parser_class=type(articles)
    )
    article_get = article_actions.add_parser("get", help="retrieve an article by ID")
    article_get.add_argument("id", help="Feedly article ID")
    article_get.set_defaults(handler=_get_article, supports_markdown=True)
    article_resolve = article_actions.add_parser(
        "resolve-url", help="import a publisher URL into the configured board and return its ID"
    )
    article_resolve.add_argument("url", type=http_url, help="exact publisher URL to resolve")
    article_resolve.set_defaults(handler=_resolve_url, validate=_validate_resolve_url)

    streams = commands.add_parser("streams", help="read a Feedly stream")
    stream_actions = streams.add_subparsers(
        dest="streams_command", required=True, parser_class=type(streams)
    )
    stream_read = stream_actions.add_parser("read", help="read entries from a stream ID")
    stream_read.add_argument("id", help="Feedly stream ID")
    stream_read.add_argument(
        "--count", type=positive_int, default=20, help="maximum entries (default: 20)"
    )
    stream_read.add_argument("--continuation", help="continuation token from a prior response")
    stream_read.add_argument(
        "--unread-only", action="store_true", help="return unread entries only"
    )
    stream_read.set_defaults(handler=_read_stream, supports_markdown=True)
