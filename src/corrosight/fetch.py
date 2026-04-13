from __future__ import annotations

import ssl
from dataclasses import dataclass, field
from email.message import Message
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import certifi


DEFAULT_UA = (
    "CorroSight/0.2 (+https://github.com/rashedhasan090/corrosight; authorized security testing)"
)


def _headers_subset(msg: Message | None, *, limit: int = 24) -> dict[str, str]:
    if msg is None:
        return {}
    out: dict[str, str] = {}
    for i, (k, v) in enumerate(msg.items()):
        if i >= limit:
            break
        lk = k.lower()
        if lk in {"set-cookie", "cookie", "authorization"}:
            out[k] = "<redacted>"
        else:
            out[k] = v[:500]
    return out


@dataclass
class FetchResult:
    url: str
    status_code: int | None
    body: bytes
    content_type: str | None
    error: str | None = None
    headers: dict[str, str] = field(default_factory=dict)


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
            hdrs = _headers_subset(resp.headers)
            body = resp.read(max_bytes + 1)
            if len(body) > max_bytes:
                body = body[:max_bytes]
            return FetchResult(
                url=url,
                status_code=status,
                body=body,
                content_type=ctype,
                headers=hdrs,
            )
    except HTTPError as e:
        body = e.read(max_bytes) if e.fp else b""
        hdrs = _headers_subset(getattr(e, "headers", None))
        return FetchResult(
            url=url,
            status_code=e.code,
            body=body,
            content_type=None,
            error=str(e),
            headers=hdrs,
        )
    except URLError as e:
        return FetchResult(url=url, status_code=None, body=b"", content_type=None, error=str(e))
    except OSError as e:
        return FetchResult(url=url, status_code=None, body=b"", content_type=None, error=str(e))
