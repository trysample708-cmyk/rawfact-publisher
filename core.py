"""Offline validation, SEO rubric, schedule and durable upload receipts."""

import re
import sqlite3
from datetime import UTC, datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30), "IST")


def schedule_utc(day, clock, now=None):
    target = datetime.combine(day, clock).replace(tzinfo=IST).astimezone(UTC)
    if target <= (now or datetime.now(UTC)) + timedelta(minutes=2):
        raise ValueError("Choose a publishing time more than 2 minutes in the future.")
    return target.isoformat(timespec="seconds").replace("+00:00", "Z")


def tags_cost(tags):
    return sum(len(t) + (2 if " " in t else 0) for t in tags) + max(0, len(tags) - 1)


def split_tags(text):
    return [t.strip() for t in re.split(r"[,\n]", text) if t.strip()]


def unique(items):
    seen = set()
    result = []
    for item in items:
        s = str(item).strip()
        if s and s.casefold() not in seen:
            result.append(s)
            seen.add(s.casefold())
    return result


def clean(s):
    return str(s).replace("<", "").replace(">", "").strip()


def normalize(data):
    strings = ("title", "description", "primary_keyword", "summary", "fact_notes")
    if (
        not isinstance(data, dict)
        or any(not isinstance(data.get(k), str) for k in strings)
        or any(
            not isinstance(data.get(k), list)
            or not all(isinstance(v, str) for v in data[k])
            for k in ("tags", "hashtags")
        )
    ):
        raise ValueError(
            "Invalid metadata. Please review the video and enter details manually."
        )
    tags = []
    for tag in unique(clean(x).lstrip("#") for x in data["tags"]):
        if 2 <= len(tag) <= 100 and tags_cost(tags + [tag]) <= 500:
            tags.append(tag)
    hashes = unique(
        "#" + re.sub(r"[^\w\u0900-\u097f]", "", str(x).lstrip("#"))
        for x in data["hashtags"]
    )
    hashes = [x for x in hashes if len(x) > 1][:5]
    desc = clean(data["description"])
    # Keep hashtag placement separate until composing the final description.
    desc = re.sub(r"(?<!\w)#[^\s#]+", "", desc).strip()
    return {
        "title": clean(data["title"])[:100].strip(),
        "description": desc,
        "tags": tags,
        "hashtags": hashes,
        "keyword": clean(data["primary_keyword"]),
        "summary": clean(data["summary"]),
        "fact_notes": clean(data["fact_notes"]),
    }


def full_description(description, hashtags):
    return description.strip() + ("\n\n" + " ".join(hashtags) if hashtags else "")


def validate(title, description, tags, hashtags):
    errors = []
    if not title.strip() or len(title) > 100 or "\n" in title or "\r" in title:
        errors.append("Title must be 1–100 characters on a single line.")
    if (
        not description.strip()
        or len(full_description(description, hashtags).encode("utf-8")) > 5000
    ):
        errors.append(
            "Description must be non-empty and at most 5,000 UTF-8 bytes including hashtags."
        )
    if any(c in title + description + "".join(tags) for c in "<>"):
        errors.append("Remove angle brackets from metadata.")
    if tags_cost(tags) > 500 or any(not 2 <= len(t) <= 100 for t in tags):
        errors.append(
            "Tags must fit the 500-character combined limit; individual tags 2–100 characters."
        )
    if len(unique(tags)) != len(tags):
        errors.append("Remove duplicate tags.")
    if (
        len(hashtags) > 5
        or len(unique(hashtags)) != len(hashtags)
        or any(not re.fullmatch(r"#[\w\u0900-\u097f]+", x) for x in hashtags)
    ):
        errors.append(
            "Use up to five distinct hashtags, each beginning with # and containing no spaces or punctuation."
        )
    return errors


def quality(title, description, tags, hashtags, keyword):
    # This is a local editorial checklist, not a platform score or ranking prediction.
    k = keyword.strip().casefold()
    t = title.casefold()
    d = description.casefold()
    rules = [
        ("Title is 30–75 characters", 15, 30 <= len(title) <= 75),
        ("Primary keyword appears in title", 20, bool(k and k in t)),
        ("Primary keyword in opening 200 characters", 20, bool(k and k in d[:200])),
        ("Description is 80–1000 characters", 15, 80 <= len(description) <= 1000),
        (
            "5–15 distinct tags within budget",
            10,
            5 <= len(tags) <= 15
            and len(unique(tags)) == len(tags)
            and tags_cost(tags) <= 500,
        ),
        (
            "Primary keyword matches a tag",
            10,
            bool(k and any(k in x.casefold() for x in tags)),
        ),
        (
            "2–5 distinct hashtags",
            10,
            2 <= len(hashtags) <= 5 and len(unique(hashtags)) == len(hashtags),
        ),
    ]
    return sum(points for _, points, ok in rules if ok), rules


def upload_body(
    title, description, tags, hashtags, category, kids, synthetic, when, mode
):
    errors = validate(title, description, tags, hashtags)
    if errors:
        raise ValueError("; ".join(errors))
    status = {
        "privacyStatus": "private",
        "selfDeclaredMadeForKids": bool(kids),
        "containsSyntheticMedia": bool(synthetic),
    }
    if mode == "Schedule":
        if not when:
            raise ValueError("Missing publishing date.")
        if datetime.fromisoformat(when) <= datetime.now(UTC):
            raise ValueError("Publishing date is in the past.")
        status["publishAt"] = when
    elif mode != "Private draft":
        raise ValueError("Unknown upload mode.")
    return {
        "snippet": {
            "title": title.strip(),
            "description": full_description(description, hashtags),
            "tags": tags,
            "categoryId": str(category),
            "defaultLanguage": "hi",
            "defaultAudioLanguage": "hi",
        },
        "status": status,
    }


class Journal:
    def __init__(self, path):
        self.path = path
        with sqlite3.connect(path) as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS uploads (channel TEXT, digest TEXT, filename TEXT, state TEXT, video_id TEXT, detail TEXT, updated TEXT, PRIMARY KEY(channel,digest))"
            )

    def reserve(self, channel, digest, filename):
        try:
            with sqlite3.connect(self.path) as db:
                db.execute(
                    "INSERT INTO uploads VALUES (?,?,?,?,?,?,?)",
                    (
                        channel,
                        digest,
                        filename,
                        "pending",
                        None,
                        "Upload started; check Studio before retrying.",
                        datetime.now(UTC).isoformat(),
                    ),
                )
            return True
        except sqlite3.IntegrityError:
            return False

    def record(self, channel, digest, state, video_id=None, detail=""):
        with sqlite3.connect(self.path) as db:
            db.execute(
                "UPDATE uploads SET state=?, video_id=?, detail=?, updated=? WHERE channel=? AND digest=?",
                (
                    state,
                    video_id,
                    detail,
                    datetime.now(UTC).isoformat(),
                    channel,
                    digest,
                ),
            )

    def history(self):
        with sqlite3.connect(self.path) as db:
            db.row_factory = sqlite3.Row
            return [
                dict(x)
                for x in db.execute("SELECT * FROM uploads ORDER BY updated DESC")
            ]

    def forget(self, channel, digest):
        with sqlite3.connect(self.path) as db:
            db.execute(
                "DELETE FROM uploads WHERE channel=? AND digest=? AND state IN ('pending','uncertain')",
                (channel, digest),
            )


def confirmed_state(status, expected_time):
    """Classify the status from an independent lookup after insert."""
    if not isinstance(status, dict) or status.get("privacyStatus") != "private":
        return "check Studio"
    if status.get("uploadStatus") in ("failed", "rejected", "deleted"):
        return "check Studio"
    actual = status.get("publishAt")
    if not expected_time:
        return "check Studio" if actual else "private"
    try:

        def parse(value):
            dt = datetime.fromisoformat(value)
            if dt.tzinfo is None:
                raise ValueError("No timezone")
            return dt.astimezone(UTC)

        if parse(actual) == parse(expected_time):
            return "scheduled"
    except (ValueError, TypeError, AttributeError):
        pass
    return "check Studio"


def reset_review(state, selection):
    """Changing the file, channel, disclosures or schedule cancels confirmation."""
    if state.get("reviewed_selection") != selection:
        state["reviewed_selection"] = selection
        state["review"] = False
