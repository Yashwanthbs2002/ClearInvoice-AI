"""Stop after a fixed number of AI questions a day, so that strangers cannot use up the Gemini key."""

from datetime import date
from functools import lru_cache
from threading import Lock

from pydantic_settings import BaseSettings, SettingsConfigDict


class LimitSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    daily_questions: int = 50


class DailyLimit:
    """The count is in memory, so it also starts again at 0 when the app restarts."""

    def __init__(self, allowed):
        self.allowed = allowed
        self.day = None
        self.used = 0
        self.lock = Lock()  # two people can ask at the same moment

    def take(self, today=None):
        """Count one question. Return False when today's questions are used up."""
        today = today or date.today()
        with self.lock:
            if today != self.day:
                self.day, self.used = today, 0
            if self.used >= self.allowed:
                return False
            self.used += 1
            return True


@lru_cache
def get_limit():
    return DailyLimit(LimitSettings().daily_questions)
