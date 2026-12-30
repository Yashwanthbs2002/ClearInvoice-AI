"""Check a Gemini key and save it in .env. The key is never shown."""

from getpass import getpass
from pathlib import Path

from google import genai
from google.genai import errors

ENV_FILE = Path(".env")


def save_key(key):
    lines = ENV_FILE.read_text(encoding="utf-8").splitlines()
    lines = [line for line in lines if not line.startswith("GEMINI_API_KEY=")]
    ENV_FILE.write_text("\n".join([*lines, f"GEMINI_API_KEY={key}"]) + "\n", encoding="utf-8")


def main():
    key = getpass("New Gemini key (nothing shows while you paste): ").strip()
    if not key:
        raise SystemExit("STOPPED: no key was given. Nothing was saved.")
    client = genai.Client(api_key=key)
    try:
        next(iter(client.models.list()))  # free, and it fails when the key is wrong
    except errors.ClientError as error:
        raise SystemExit(f"STOPPED: Google refused this key (error {error.code}). Nothing was saved.")
    except Exception as error:
        raise SystemExit(f"STOPPED: could not reach Google ({type(error).__name__}). Nothing was saved.")
    save_key(key)
    print("KEY SAVED")


if __name__ == "__main__":
    main()
