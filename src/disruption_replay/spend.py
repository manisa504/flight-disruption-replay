"""A hard limit on model spending. The Google budget only sends email, so code stops the calls."""
import json
import os
from datetime import datetime, timezone

from .ingest import DB

# USD for one million tokens (input, output) on the global endpoint, read on 2026-12-26 from
# https://cloud.google.com/vertex-ai/generative-ai/pricing. Reasoning tokens count as output.
# For 3.7 and 3.8 Flash this is the higher price that starts on 2027-01-01.
PRICES = {"gemini-3.8-flash": (1.50, 7.50), "gemini-3.7-flash": (1.50, 7.50), "gemini-3.5-flash-lite": (0.30, 2.50)}
MONTHLY_LIMIT = 20.0
LEDGER = DB.parent / "spend.json"


class SpendingLimit(RuntimeError):
    pass


class Ledger:
    def __init__(self, path=LEDGER, limit=None, month=None):
        self.path, self.limit = path, float(os.getenv("GEMINI_MONTHLY_LIMIT", MONTHLY_LIMIT)) if limit is None else limit
        self.month = month or f"{datetime.now(timezone.utc):%Y-%m}"
        self.data = json.loads(path.read_text()) if path.exists() else {}

    @property
    def spent(self):
        return self.data.get(self.month, 0.0)

    def check(self, model):
        """Call before each request. An unknown price also stops the request."""
        if model not in PRICES:
            raise SpendingLimit(f"No price is recorded for {model}.")
        if self.spent >= self.limit:
            raise SpendingLimit(f"The estimated cost this month is ${self.spent:.2f}. The limit is ${self.limit:.2f}.")

    def add(self, model, tokens_in, tokens_out):
        cost = (tokens_in * PRICES[model][0] + tokens_out * PRICES[model][1]) / 1e6
        self.data[self.month] = self.spent + cost
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2) + "\n")
        return cost
