"""Check a running container from the inside: the dashboard, the API and the database."""

import os
import time

import httpx

DASHBOARD = "http://127.0.0.1:8510/_stcore/health"
API = "http://127.0.0.1:8010"


def wait_for(url, seconds=90):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if httpx.get(url, timeout=5).status_code == 200:
                return
        except httpx.RequestError:
            pass
        time.sleep(1)
    raise SystemExit(f"STOPPED: no answer from {url}")


def main():
    wait_for(DASHBOARD)
    wait_for(API + "/health")
    answer = httpx.get(
        API + "/summary", params={"name": "bluekite"},
        headers={"X-API-Key": os.environ["APP_API_KEY"]}, timeout=20,
    )
    answer.raise_for_status()
    invoices = answer.json()["invoices"]
    if invoices != 14:  # the number in the made-up data
        raise SystemExit(f"STOPPED: expected 14 open bluekite invoices, got {invoices}")
    print("CONTAINER OK: the dashboard, the API and the database work")


if __name__ == "__main__":
    main()
