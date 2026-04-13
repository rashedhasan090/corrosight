from __future__ import annotations

import ssl
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import certifi


DEFAULT_UA = (
    "CorroSight/0.1 (+https://github.com/rashedhasan090/corrosight; research OSINT tool)"
)


@dataclass
class FetchResult:
    url: str
    status_code: int | None
    body: bytes
    content_type: str | None
    error: str | None = None


def fetch_url(
    url: str,
    *,
    timeout: float = 20.0,
    max_bytes: int = 1_000_000,
    user_agent: str = DEFAULT_UA,
) -> FetchResult:
    req = Request(url, headers={"User-Agent": user_agent})
    ssl_ctx = ssl.create_default_context(cafile=certifi.where())
    try:
        with urlopen(  # noqa: S310 - intentional URL fetch for OSINT
            req,
            timeout=timeout,
            context=ssl_ctx,
        ) as resp:
            status = getattr(resp, "status", None)
            ctype = resp.headers.get_content_type() if resp.headers else None
            body = resp.read(max_bytes + 1)
            if len(body) > max_bytes:
                body = body[:max_bytes]
            return FetchResult(url=url, status_code=status, body=body, content_type=ctype)
    except HTTPError as e:
        body = e.read(max_bytes) if e.fp else b""
        return FetchResult(
            url=url,
            status_code=e.code,
            body=body,
            content_type=None,
            error=str(e),
        )
    except URLError as e:
        return FetchResult(url=url, status_code=None, body=b"", content_type=None, error=str(e))
    except OSError as e:
        return FetchResult(url=url, status_code=None, body=b"", content_type=None, error=str(e))
