"""How many people live in the building, from the homes the resident counts (D172).

The resident types how many flats or homes the building has (D174: a number, no ranges); the people are that number
times the country's average household size (UN DESA, Database on Household Size and Composition 2022 [132], the
latest survey per country, in household_size.json), rounded up. It may only raise a level through the consequence
rule (consequence.py), never lower one. An estimate, not a count: the survey year and the country are shown with it."""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

TABLE = Path(__file__).with_name("household_size.json")
FLATS_MAX = 2000  # more homes than this in one building is a typing slip, not an answer
# people -> the drawing's people answer that consequence.py reads (builder_art.js PEOPLE)
BUCKETS = ((5, "few"), (20, "family"), (100, "many"))


@lru_cache(maxsize=1)
def _countries() -> dict:
    return json.loads(TABLE.read_text(encoding="utf-8"))["countries"]


def household(code) -> dict | None:
    """{"code", "size", "country", "year", "survey"} for an ISO alpha-2 code, or None when the table has no survey."""
    if not isinstance(code, str):
        return None
    row = _countries().get(code.upper())
    return {"code": code.upper(), **row} if row else None


def bucket(people: float) -> str:
    return next((b for top, b in BUCKETS if people <= top), "crowd")


def people(flats, code) -> dict | None:
    """The estimate for the expert: {"people", "bucket", "size", "country", "year", "survey"}; None when the homes
    or the country's survey are not known (then nothing is guessed)."""
    hh = household(code)
    if isinstance(flats, bool) or not isinstance(flats, int) or not 1 <= flats <= FLATS_MAX or hh is None:
        return None
    n = math.ceil(flats * hh["size"])
    return {"people": n, "bucket": bucket(n), **{k: hh[k] for k in ("size", "country", "year", "survey")}}
