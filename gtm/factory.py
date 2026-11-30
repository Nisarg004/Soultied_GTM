"""Message factory: one cached variant per (trigger, country group, source, channel).

The writer never sees a person. Names, prices and dates are filled in here, on this computer.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import unicodedata
from datetime import datetime
from functools import lru_cache
from typing import Any

from pydantic import BaseModel, ValidationError

from gtm.config import ROOT, brand, load_yaml, settings
from gtm.guard import SLOT, CopyLike, judge, length_problems, lint_copy, lint_text, price_group
from gtm.llm.base import LLMError, LLMResult, Provider
from gtm.schema import iso

TEMPLATES = ROOT / "gtm" / "templates"
NAME_MAX = 30


class Copy(CopyLike):
    """A draft with slots such as {recipient}."""


class Spec(BaseModel):
    moment: str
    slots: dict[str, list[str]]
    share: bool
    fallback: Copy


class Variant(BaseModel):
    id: int
    copy_: Copy
    provenance: dict[str, Any]


class Person(BaseModel):
    name: str | None = None
    country: str | None = None


class Message(BaseModel):
    """What the founder approves and the recipient sees."""

    subject: str
    text: str
    share_text: str
    card: str
    link: str
    has_card: bool = False
    problems: list[str] = []

    @property
    def body(self) -> str:
        """The full email: the text, the share kit, the link, and how to stop these emails."""
        words = shared_text()
        withdraw = settings()["links"]["base"].rstrip("/") + settings()["links"]["withdraw_path"]
        parts = [self.text]
        if self.share_text:
            parts += [words["share_intro"], self.share_text]
            parts += [words["card_line"]] if self.has_card else []
        parts += [words["open_link"].format(link=self.link), words["footer"].format(withdraw_link=withdraw)]
        return "\n\n".join(parts)


@lru_cache
def specs() -> dict[str, Spec]:
    merged: dict[str, Any] = {}
    for name in ("seat", "week1", "keep"):
        merged |= load_yaml(TEMPLATES / f"{name}.yaml")
    return {trigger: Spec.model_validate(raw) for trigger, raw in merged.items()}


@lru_cache
def shared_text() -> dict[str, Any]:
    return load_yaml(TEMPLATES / "shared.yaml")


COPY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {k: {"type": "string"} for k in ("subject", "body", "share_text", "card")},
    "required": ["subject", "body", "share_text", "card"],
    "additionalProperties": False,
}


def build_prompt(trigger: str, country_group: str, source: str, channel: str,
                 problems: list[str], feedback: list[str]) -> str:
    """Takes no personal data on purpose: there is no argument that could carry any."""
    spec, b, limits = specs()[trigger], brand(), settings()["limits"]
    glossary = "\n".join(f"- {term}: include one of {g['explained_by']}" for term, g in b["glossary"].items())
    needed = {field: ["{" + s + "}" for s in slots] for field, slots in spec.slots.items()}
    share = (
        f"share_text: a WhatsApp message the reader can forward, in their own voice, at most "
        f"{limits['share_text_chars']} characters" if spec.share else 'share_text: an empty string ""'
    )
    lines = [
        "Write one message for Soultied, a shared pixel-art home for long-distance couples.",
        f"Moment: {spec.moment}",
        f"Reader group: {'India' if country_group == 'IN' else 'outside India'}; first heard of Soultied through "
        f"{source}; reading by {channel}.",
        "", "Sounds like Soultied: " + " | ".join(b["voice"]["sounds_like"]),
        "Never like: " + " | ".join(b["voice"]["never_like"]),
        "Rules:", *[f"- {rule}" for rule in b["voice"]["rules"]],
        "- Use only features named in the moment above. Don't invent facts, numbers or quotes.",
        "- Use plain language and no exclamation marks. Never type a price: use the price slots.",
        "", "If you use one of these words, explain it in the same message:", glossary,
        "", "Return JSON with:",
        "subject: an email subject line",
        f"body: the email, at most {limits['email_words']} words, starting 'Hi {{recipient}},'. "
        "Don't add a link, sign-off or unsubscribe line, because they're added later.",
        share,
        f"card: an in-app card, at most {limits['card_chars']} characters, that makes sense on its own",
        f"Required slots by field: {json.dumps(needed)}",
        "Other slots you can use: {recipient} is the reader" + (
            "." if trigger.startswith("S") else ", {other} is their partner."),
    ]
    if problems:
        lines += ["", "Your last draft failed these checks, so fix them: " + "; ".join(problems)]
    if feedback:
        lines += ["", "The founder rejected earlier versions for: " + "; ".join(feedback) + ". Try a different angle."]
    return "\n".join(lines)


def log_usage(conn: sqlite3.Connection, role: str, result: LLMResult, now: datetime) -> None:
    with conn:
        conn.execute(
            "INSERT INTO llm_usage (at, role, model, input_tokens, output_tokens, cost_usd) VALUES (?, ?, ?, ?, ?, ?)",
            (iso(now), role, result.model, result.input_tokens, result.output_tokens, result.cost_usd()),
        )


def retire_variant(conn: sqlite3.Connection, variant_id: int, reason: str) -> None:
    with conn:
        conn.execute("UPDATE variants SET retired = 1, retired_reason = ? WHERE id = ?", (reason, variant_id))


class Factory:
    """Create one per run: after a provider error, it uses templates for the rest of that run."""

    def __init__(self, conn: sqlite3.Connection, provider: Provider) -> None:
        self._conn, self._provider, self._down = conn, provider, False

    def variant(self, trigger: str, country_group: str, source: str, channel: str, now: datetime) -> Variant:
        style = hashlib.sha256(
            build_prompt(trigger, country_group, source, channel, [], []).encode()).hexdigest()[:12]
        key = "|".join((trigger, country_group, source, channel, self._provider_family(), style))
        row = self._conn.execute(
            "SELECT id, copy, provenance FROM variants WHERE cache_key = ? AND retired = 0 ORDER BY id DESC LIMIT 1",
            (key,),
        ).fetchone()
        if row:
            return Variant(id=row["id"], copy_=Copy.model_validate_json(row["copy"]),
                           provenance=json.loads(row["provenance"]))
        feedback = [r["retired_reason"] for r in self._conn.execute(
            "SELECT retired_reason FROM variants WHERE cache_key = ? AND retired = 1 AND retired_reason != 'llm_error'"
            " ORDER BY id", (key,))]
        copy, provenance = self._write(trigger, country_group, source, channel, feedback, now)
        failed = provenance["fallback_reason"] == "llm_error"
        with self._conn:   # a template used because the LLM was down is kept for the audit, but never reused
            new_id = self._conn.execute(
                "INSERT INTO variants (cache_key, copy, provenance, created_at, retired, retired_reason) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (key, copy.model_dump_json(), json.dumps(provenance), iso(now), int(failed),
                 "llm_error" if failed else None),
            ).lastrowid
        assert new_id is not None
        return Variant(id=new_id, copy_=copy, provenance=provenance)

    def _provider_family(self) -> str:
        return "any" if self._provider.name == "down" else self._provider.name

    def _write(self, trigger: str, country_group: str, source: str, channel: str,
               feedback: list[str], now: datetime) -> tuple[Copy, dict[str, Any]]:
        spec = specs()[trigger]
        attempts: list[dict[str, Any]] = []
        problems: list[str] = []
        provenance: dict[str, Any] = {
            "provider": self._provider.name, "model": None, "prompt_hash": None, "attempts": attempts,
            "regenerations": 0, "fallback": False, "fallback_reason": None,
        }
        try:
            if self._down:
                raise LLMError("the provider already failed in this run")
            for attempt in range(settings()["limits"]["regenerations"] + 1):
                prompt = build_prompt(trigger, country_group, source, channel, problems, feedback)
                task = {"kind": "message", "trigger": trigger, "attempt": attempt, "rejected": len(feedback)}
                result = self._provider.complete_json("writer", prompt, COPY_SCHEMA, task)
                log_usage(self._conn, "writer", result, now)
                provenance |= {"model": result.model, "regenerations": attempt,
                               "prompt_hash": hashlib.sha256(prompt.encode()).hexdigest()[:16]}
                record: dict[str, Any] = {"draft": result.data, "lint": [], "scores": {}, "judge_reason": ""}
                attempts.append(record)
                try:
                    copy = Copy.model_validate(result.data)
                except ValidationError:
                    record["lint"] = problems = ["malformed_reply"]
                    continue
                record["lint"] = problems = lint_copy(copy, trigger)
                if problems:
                    continue
                scores, judged = judge(self._provider, copy, trigger, spec.moment)
                log_usage(self._conn, "judge", judged, now)
                record |= {"scores": scores.numbers(), "judge_reason": scores.reason}
                if scores.passed():
                    return copy, provenance
                problems = [f"judge: {scores.reason}"]
            provenance |= {"fallback": True, "fallback_reason": "guard_failed"}
        except LLMError as exc:
            self._down = True
            provenance |= {"fallback": True, "fallback_reason": "llm_error", "error": str(exc)}
        return spec.fallback, provenance


# --- filling slots locally ---------------------------------------------------------------------

def clean_name(name: str | None, default: str) -> str:
    """Names come from users, so only letters, spaces, hyphens and apostrophes are allowed."""
    text = " ".join((name or "").split(" ")).strip()
    allowed = all(unicodedata.category(ch)[0] in "LM" or ch in " '’-" for ch in text)
    return text if text and allowed and len(text) <= NAME_MAX else default


def _recap(letters: int, movies: int) -> str:
    lines = shared_text()["recap_lines"]
    key = "both" if letters and movies else ("letters" if letters else "movies")
    return lines[key].format(letters=letters, movies=movies)


def slot_values(trigger: str, person: Person, facts: dict[str, str], link: str) -> dict[str, str]:
    words, cfg = shared_text(), settings()
    prices = cfg["prices"][price_group(person.country)]
    limits = words["limit_lines"]
    limit = limits.get(facts.get("limit", ""), limits["default"])
    moments = words["moment_lines"]
    # Before the partner joins, they aren't a user, so a Seat message must never name them.
    other = None if trigger.startswith("S") else facts.get("other")
    return {
        "recipient": clean_name(person.name, words["names"]["recipient"]),
        "other": clean_name(other, words["names"]["other"]),
        "link": link, "price_monthly": prices["monthly"], "price_yearly": prices["yearly"],
        "refund_days": str(cfg["prices"]["refund_days"]),
        "limit_line": limit.format(free_nights=cfg["prices"]["free_movie_nights"]),
        "end_day": facts.get("end_day", ""),
        "last_moment": moments.get(facts.get("last_moment", ""), moments["default"]),
        "recap_line": _recap(int(facts.get("letters", 0)), int(facts.get("movies", 0))),
    }


def fill(copy: CopyLike, trigger: str, person: Person, facts: dict[str, str], link: str,
         share_link: str | None = None) -> Message:
    """Fill every slot, then check the result. `share_link` is what the partner or a friend opens."""
    values = slot_values(trigger, person, facts, share_link or link)

    def put(text: str) -> str:
        return SLOT.sub(lambda m: values.get(m.group(1), m.group(0)), text)

    message = Message(subject=put(copy.subject), text=put(copy.body), share_text=put(copy.share_text),
                      card=put(copy.card), link=link, has_card=trigger.startswith("S"))
    message.problems = filled_problems(message, person.country)
    return message


def filled_problems(message: Message, country: str | None) -> list[str]:
    """Checks on final text: lengths, prices and leftover slots. Wording was checked before filling."""
    problems = length_problems(CopyLike(subject=message.subject, body=message.text,
                                        share_text=message.share_text, card=message.card))
    for text in (message.subject, message.text, message.share_text, message.card):
        problems += [p for p in lint_text(text, country=country or "") if p in {"wrong_currency", "unknown_price"}]
        problems += ["leftover_slot"] if SLOT.search(text) else []
    return list(dict.fromkeys(problems))


def edited_problems(message: Message, country: str | None) -> list[str]:
    """A founder edit gets the full lint, because its wording is new."""
    problems = filled_problems(message, country)
    for text in (f"{message.subject}\n{message.text}", message.share_text, message.card):
        problems += lint_text(text, country=country or "")
    return list(dict.fromkeys(problems))
