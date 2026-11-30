"""Generate traffic with success, slow responses, and HTTP 503 failures."""

import argparse
import time
from urllib.error import HTTPError
from urllib.request import urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=int, default=90)
    parser.add_argument("--url", default="http://127.0.0.1:8003")
    args = parser.parse_args()

    end = time.monotonic() + args.seconds
    count = 0
    while time.monotonic() < end:
        count += 1
        fail = count % 10 == 0
        delay = 180 if count % 5 == 0 else 20
        url = f"{args.url}/api/work?delay_ms={delay}&fail={int(fail)}"
        try:
            with urlopen(url, timeout=3) as response:
                response.read()
        except HTTPError as exc:
            if exc.code != 503:
                raise
        time.sleep(0.08)
    print(f"Generated {count} requests, including {count // 10} HTTP 503 responses")


if __name__ == "__main__":
    main()
