"""Validation for publisher URLs passed to Feedly."""

from __future__ import annotations

import ipaddress
import re
import unicodedata
from urllib.parse import urlsplit

from feedly_cli.errors import FeedlyError


def validate_url(url: str) -> None:
    """Validate an absolute HTTP(S) URI/IRI without changing its spelling."""
    message = (
        "Provide an absolute HTTP(S) URL with a valid host, port and percent escapes, "
        "without credentials, whitespace or control characters."
    )
    try:
        if (
            not isinstance(url, str)
            or not url
            or any(
                char.isspace()
                or unicodedata.category(char) in {"Cc", "Cf", "Cs"}
                or char in '\\<>"{}|^`'
                for char in url
            )
            or re.search(r"%(?![0-9A-Fa-f]{2})", url)
        ):
            raise ValueError
        parsed = urlsplit(url)
        host = parsed.hostname
        if parsed.scheme.lower() not in {"http", "https"} or not host or "@" in parsed.netloc:
            raise ValueError
        if "%" in host or parsed.netloc.endswith(":"):
            raise ValueError
        if parsed.port is not None and not 1 <= parsed.port <= 65535:
            raise ValueError
        if parsed.netloc.startswith("["):
            ipaddress.IPv6Address(host)
            suffix = parsed.netloc[parsed.netloc.index("]") + 1 :]
            if suffix and not re.fullmatch(r":[0-9]+", suffix):
                raise ValueError
        else:
            if any(char in parsed.netloc for char in "[]") or ":" in host:
                raise ValueError
            ascii_host = host.encode("idna").decode("ascii").rstrip(".")
            if (
                not ascii_host
                or len(ascii_host) > 253
                or any(
                    not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label)
                    for label in ascii_host.split(".")
                )
            ):
                raise ValueError
            if re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+", ascii_host):
                ipaddress.IPv4Address(ascii_host)
        if any(char in parsed.path + parsed.query + parsed.fragment for char in "[]"):
            raise ValueError
    except (ValueError, UnicodeError) as exc:
        raise FeedlyError("bad_request", message) from exc
