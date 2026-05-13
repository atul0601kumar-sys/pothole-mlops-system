import time
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import HTTPException, Request, status

from app.config import get_settings


class InMemoryRateLimiter:
    def __init__(self, limit_per_minute: int):
        self.limit_per_minute = limit_per_minute
        self.requests: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.time()
        window_start = now - 60
        request_times = self.requests[key]
        while request_times and request_times[0] < window_start:
            request_times.popleft()
        if len(request_times) >= self.limit_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please retry later.",
            )
        request_times.append(now)


rate_limiter = InMemoryRateLimiter(get_settings().api_rate_limit_per_minute)


def rate_limit_dependency(request: Request) -> None:
    client_host = request.client.host if request.client else "anonymous"
    rate_limiter.check(client_host)
