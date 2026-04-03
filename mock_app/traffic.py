"""Standalone traffic simulator — sends continuous requests to the mock app."""
import asyncio
import random
import time

import httpx

BASE_URL = "http://localhost:8000"

ENDPOINTS = [
    ("GET", "/health"),
    ("GET", "/api/users/1"),
    ("GET", "/api/users/999"),
    ("POST", "/api/users"),
    ("GET", "/api/orders"),
    ("POST", "/api/orders"),
    ("POST", "/api/process"),
    ("POST", "/api/upload"),
    ("POST", "/api/auth/login"),
]

PAYLOADS: dict[str, dict] = {
    "POST /api/users": {"name": "Test User", "email": "test@example.com"},
    "POST /api/orders": {"item": "widget", "quantity": 2, "price": 9.99},
    "POST /api/process": {"task": "generate-report", "priority": 1},
    "POST /api/upload": {"filename": "data.csv", "size_bytes": 4096},
    "POST /api/auth/login": {"username": "admin", "password": "password"},
}


async def send_request(client: httpx.AsyncClient) -> tuple[int, float]:
    method, path = random.choice(ENDPOINTS)
    key = f"{method} {path}"
    payload = PAYLOADS.get(key)
    start = time.monotonic()
    try:
        if method == "GET":
            resp = await client.get(BASE_URL + path, timeout=10)
        else:
            resp = await client.post(BASE_URL + path, json=payload, timeout=10)
        elapsed_ms = (time.monotonic() - start) * 1000
        return resp.status_code, elapsed_ms
    except Exception:
        elapsed_ms = (time.monotonic() - start) * 1000
        return 0, elapsed_ms


async def main() -> None:
    total = 0
    errors = 0
    total_ms = 0.0
    window_start = time.monotonic()

    async with httpx.AsyncClient() as client:
        print("Traffic simulator started. Press Ctrl+C to stop.\n")
        while True:
            # Send 5–15 requests per second
            batch = random.randint(5, 15)
            tasks = [send_request(client) for _ in range(batch)]
            results = await asyncio.gather(*tasks)

            for status, ms in results:
                total += 1
                total_ms += ms
                if status >= 500 or status == 0:
                    errors += 1

            # Print summary every 10 seconds
            elapsed = time.monotonic() - window_start
            if elapsed >= 10:
                avg_ms = total_ms / total if total else 0
                error_rate = errors / total * 100 if total else 0
                print(
                    f"[{time.strftime('%H:%M:%S')}] "
                    f"requests={total}  errors={errors}  "
                    f"error_rate={error_rate:.1f}%  avg_latency={avg_ms:.0f}ms"
                )
                window_start = time.monotonic()

            await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())
