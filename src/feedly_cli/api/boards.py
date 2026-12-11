"""Team board operations and publisher URL imports."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from feedly_cli.errors import FeedlyError

from .streams import StreamAPI
from .transport import APITransport
from .url_validation import validate_url


class BoardAPI:
    def __init__(
        self,
        transport: APITransport,
        streams: StreamAPI,
    ) -> None:
        self.transport = transport
        self.streams = streams

    def stream(
        self,
        board_id: str,
        count: int = 20,
        continuation: str | None = None,
        unread_only: bool = False,
    ) -> Any:
        return self.streams.contents(board_id, count, continuation, unread_only)

    def add_entry(self, board_id: str, entry_id: str) -> Any:
        return self.transport.request(
            f"/v3/tags/{quote(board_id, safe='')}",
            method="put",
            data={"entryId": entry_id},
        )

    def import_url(self, board_id: str, url: str) -> dict[str, Any]:
        """Import a publisher URL directly into a board and return its Feedly ID."""
        validate_url(url)
        response = self.transport.request(
            "/v3/entries/",
            method="post",
            data={
                "tags": [{"id": board_id}],
                "alternate": [{"href": url, "type": "text/html"}],
            },
        )
        if (
            not isinstance(response, list)
            or not response
            or any(not isinstance(entry_id, str) or not entry_id for entry_id in response)
        ):
            raise FeedlyError(
                "api_error",
                "Feedly returned no valid entry ID after importing the URL.",
                details={"boardId": board_id, "url": url, "response": response},
            )
        if len(set(response)) > 1:
            raise FeedlyError(
                "api_error",
                "Feedly returned multiple entry IDs after importing one URL.",
                details={
                    "boardId": board_id,
                    "url": url,
                    "matchingEntryIds": sorted(set(response)),
                },
            )
        return {
            "entryId": response[0],
            "url": url,
            "boardId": board_id,
            "method": "board_import",
        }

    def watch(
        self,
        board_id: str,
        count: int = 100,
        max_pages: int = 10,
        continuation: str | None = None,
    ) -> Any:
        if not 1 <= count <= 100 or not 1 <= max_pages <= 100:
            raise FeedlyError(
                "bad_request", "Board watch count and max_pages must each be between 1 and 100."
            )
        items: list[Any] = []
        next_continuation = continuation
        pages = 0
        response_id: str | None = None
        while pages < max_pages:
            page = self.stream(board_id, count=count, continuation=next_continuation)
            pages += 1
            if not isinstance(page, dict):
                break
            response_id = response_id or page.get("id")
            items.extend(page.get("items", []))
            next_continuation = page.get("continuation")
            if not next_continuation:
                break
        if next_continuation:
            raise FeedlyError(
                "api_error",
                "Board watch reached max_pages while more entries remain.",
                details={"boardId": board_id, "pages": pages, "continuation": next_continuation},
            )
        result: dict[str, Any] = {"items": items, "pages": pages, "continuation": next_continuation}
        if response_id is not None:
            result["id"] = response_id
        return result

    def add_url(
        self,
        board_id: str,
        url: str,
    ) -> Any:
        return self.import_url(board_id, url)
