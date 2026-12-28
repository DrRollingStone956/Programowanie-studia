import sys
import time
from concurrent.futures import ThreadPoolExecutor

import requests

API_URL = "http://localhost:8000/analyze_img"
COUNT = 20

# Użycie: python test_load.py "https://example.com/zdjecie-z-ludźmi.jpg" [liczba_żądań]
if len(sys.argv) < 2:
    print("Użycie: python test_load.py <URL_ZDJĘCIA> [liczba_żądań]")
    sys.exit(1)

TEST_IMAGE_URL = sys.argv[1]
if len(sys.argv) >= 3:
    COUNT = int(sys.argv[2])


def send_request(i: int) -> dict:
    start = time.perf_counter()
    resp = requests.get(API_URL, params={"url": TEST_IMAGE_URL}, timeout=10)
    elapsed_ms = (time.perf_counter() - start) * 1000
    return {
        "nr": i,
        "status": resp.status_code,
        "time_ms": round(elapsed_ms, 1),
        "body": resp.json(),
    }


if __name__ == "__main__":
    total_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=COUNT) as pool:
        results = list(pool.map(send_request, range(1, COUNT + 1)))

    for r in results:
        print(f"#{r['nr']:02d} HTTP {r['status']} ({r['time_ms']} ms) -> {r['body']}")

    total_ms = (time.perf_counter() - total_start) * 1000
    print(f"\nWysłano {COUNT} równoległych żądań w {total_ms:.1f} ms")
