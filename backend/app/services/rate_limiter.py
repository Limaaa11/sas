"""Per-API-key rate limiting for /v1/ingest.

Not slowapi's request-decorator limiter: that keyed off the Authorization
header via `request.headers.get("Authorization", ...)`, but /v1/ingest
authenticates the caller from `payload.api_key` in the JSON body, and never
checks that the header (if any) matches it. A caller could keep the same
body api_key while sending a different Authorization header (or omitting
it, or spoofing X-Forwarded-For to change the IP fallback) on every
request, landing in a fresh rate-limit bucket each time and never
throttling. This keys off the verified ApiKey.id instead, checked *after*
_resolve_api_key -- there's no header or IP involved, so there's nothing
for the caller to vary.
"""

from limits import RateLimitItem, parse
from limits.aio.storage import MemoryStorage
from limits.aio.strategies import FixedWindowRateLimiter

_storage = MemoryStorage()
_strategy = FixedWindowRateLimiter(_storage)
_parsed_cache: dict[str, RateLimitItem] = {}


def _parse_cached(rate: str) -> RateLimitItem:
    item = _parsed_cache.get(rate)
    if item is None:
        item = parse(rate)
        _parsed_cache[rate] = item
    return item


async def check_ingest_rate_limit(api_key_id: str, rate: str) -> bool:
    """True if this call is within the per-key ingest rate limit, False if
    it should be rejected with 429. `rate` is a limits-style string, e.g.
    "1000/hour"."""
    return await _strategy.hit(_parse_cached(rate), "ingest", api_key_id)
