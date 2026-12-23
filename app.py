import hashlib
import json
import tempfile
from datetime import datetime, time, timedelta
from pathlib import Path

import streamlit as st

from core import (
    IST,
    Journal,
    confirmed_state,
    full_description,
    quality,
    reset_review,
    schedule_utc,
    split_tags,
    tags_cost,
    upload_body,
    validate,
)
from services import channel_info, generate, read_video, upload, youtube_service

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "local_data"
DATA.mkdir(exist_ok=True, mode=0o700)
TOKEN = DATA / "youtube_token.json"
SECRET = ROOT / "client_secrets.json"
JOURNAL = Journal(DATA / "uploads.sqlite3")
st.set_page_config(page_title="RawFact Publisher", page_icon="🎬", layout="wide")
st.markdown(
    """<style> .block-container {max-width:1100px;padding-top:2rem;} [data-testid="stMetric"] {border:1px solid #334155;border-radius:12px;padding:15px;} </style>""",
    unsafe_allow_html=True,
)
st.title("RawFact Publisher")
st.caption(
    "Hindi video metadata  ·  YouTube drafts  ·  Scheduling in India Standard Time"
)


def safe_error(exc):
    # Provider exceptions can embed credentials, request headers and private URLs.
    code = getattr(exc, "code", None) or getattr(
        getattr(exc, "resp", None), "status", None
    )
    if code in (401, 403):
        return "Access denied. Check account, permissions and API configuration."
    if code == 429:
        return "Quota reached. Try later or enter metadata manually."
    return (
        "Operation failed. Check your connection, file, credentials and provider quota."
    )


def get_service(interactive=False):
    return youtube_service(SECRET, TOKEN, interactive)


with st.sidebar:
    st.header("Connections")
    key = st.text_input("Gemini API key", type="password", key="gemini_key")
    st.markdown("[Check AI Studio keys and quota](https://aistudio.google.com/apikey)")
    free = st.checkbox(
        "I verified this API key is in a Free Tier project with no paid billing attached."
    )
    model = st.text_input("Gemini model ID", placeholder="Video model ID").strip()
    st.caption(
        "No automatic paid fallback or paid search tools. Quota errors stop the operation."
    )
    st.divider()
    st.write("OAuth credentials: " + ("Found" if SECRET.exists() else "Not found"))
    if st.button("Connect YouTube", width="stretch"):
        try:
            with st.spinner("Complete Google login in the browser…"):
                st.session_state.channel = channel_info(get_service(True))
            st.success("YouTube connected.")
        except Exception as e:  # noqa: BLE001 - redact provider-specific failures
            st.error(safe_error(e))
    if TOKEN.exists() and "channel" not in st.session_state:
        try:
            st.session_state.channel = channel_info(get_service())
        except Exception:  # noqa: BLE001 - treat provider status as unverified
            st.warning("Saved login needs reconnecting.")
    ch = st.session_state.get("channel")
    if ch:
        st.text(ch["title"])
        st.text(ch["id"])
    if st.button("Forget local YouTube login", width="stretch"):
        TOKEN.unlink(missing_ok=True)
        st.session_state.pop("channel", None)
        st.rerun()
    st.caption(
        "Tokens stay on this computer. To revoke access fully, use your Google Account security settings."
    )
    st.divider()
    st.markdown("[YouTube Studio](https://studio.youtube.com/)")
    st.caption("Setup instructions: README_HINGLISH.md")

publish, history = st.tabs(["Create & schedule", "Upload history"])
with publish:
    st.subheader("01 / Video & publishing time")
    video = st.file_uploader(
        "Select your video (max 500 MB)",
        type=["mp4", "mov", "webm", "mkv", "avi", "mpeg", "mpg", "wmv", "3gp"],
    )
    if video and video.size == 0:
        st.error("Video is empty.")
        st.stop()
    digest = hashlib.sha256(video.getbuffer()).hexdigest() if video else None
    if st.session_state.get("digest") != digest:
        for k in (
            "title",
            "desc",
            "tags",
            "hashtags",
            "keyword",
            "analysis",
            "notes",
            "generated_digest",
            "review",
            "audience",
            "synthetic",
            "gemini_consent",
        ):
            st.session_state.pop(k, None)
        st.session_state.digest = digest
    a, b, c = st.columns(3)
    mode = a.radio("Visibility", ["Private draft", "Schedule"], horizontal=True)
    today = datetime.now(IST).date()
    day = b.date_input(
        "Publish date (IST)",
        value=today + timedelta(days=1),
        disabled=mode != "Schedule",
    )
    clock = c.time_input(
        "Publish time (IST)", value=time(8, 0), step=60, disabled=mode != "Schedule"
    )
    when = None
    date_error = None
    if mode == "Schedule":
        try:
            when = schedule_utc(day, clock)
            st.caption(
                "Requested time · "
                + day.strftime("%d %b %Y")
                + " • "
                + clock.strftime("%I:%M %p")
                + " IST | "
                + when
                + " UTC"
            )
        except ValueError as e:
            date_error = str(e)
            st.warning(date_error)
    shorts = (
        st.radio("Video format", ["Shorts", "Regular video"], horizontal=True)
        == "Shorts"
    )
    if video:
        st.caption(f"{video.name} · {video.size / 1024**2:.1f} MB")
        if Path(video.name).suffix.lower() in (".mp4", ".webm", ".mov"):
            st.video(video)
    st.subheader("02 / Video metadata")
    st.caption(
        "Type your own metadata for free, or send the selected video to Gemini. Always check that the title describes this clip."
    )
    if not video and st.button("Try a Hindi example"):
        st.session_state.update(
            title="Copper pipe में चुंबक धीरे क्यों गिरता है?",
            keyword="Copper pipe",
            desc="Copper pipe के अंदर गिरता चुंबक धातु में विद्युत धाराएँ पैदा करता है। इनका चुंबकीय क्षेत्र उसकी गति का विरोध करता है।",
            tags="copper pipe, eddy currents, magnet experiment, physics in Hindi, Lenz law",
            hashtags="#Physics #Science",
            review=False,
        )
        st.info("Example only. Choosing a video clears these fields.")
    consent = st.checkbox(
        "Allow Gemini to analyze this video (visuals and audio). I understand free-tier content may be used by Google to improve products.",
        key="gemini_consent",
    )
    if st.button(
        "Generate SEO with Gemini",
        type="primary",
        disabled=not (video and key and model and free and consent),
    ):
        label = st.empty()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / ("video" + Path(video.name).suffix.lower())
                p.write_bytes(video.getbuffer())
                result = generate(p, key, model, shorts, label.info)
            for field, val in [
                ("title", result["title"]),
                ("desc", result["description"]),
                ("tags", ", ".join(result["tags"])),
                ("hashtags", " ".join(result["hashtags"])),
                ("keyword", result["keyword"]),
                ("analysis", result["summary"]),
                ("notes", result["fact_notes"]),
            ]:
                st.session_state[field] = val
            st.session_state.generated_digest = digest
            st.session_state.review = False
            label.success("Metadata generated. Review before upload.")
        except Exception as e:  # noqa: BLE001 - redact provider-specific failures
            label.error(safe_error(e))
    if st.session_state.get("analysis"):
        with st.expander("Gemini video analysis & fact-check notes", expanded=True):
            st.text(st.session_state.analysis)
            st.text(
                st.session_state.get("notes")
                or "No issues flagged. Review factual claims independently."
            )

    def invalidate():
        st.session_state.review = False

    title = st.text_input(
        "YouTube title (max 100 characters)", key="title", on_change=invalidate
    )
    desc = st.text_area(
        "Description (hashtags added below)",
        key="desc",
        height=130,
        on_change=invalidate,
    )
    keyword = st.text_input(
        "Primary search keyword", key="keyword", on_change=invalidate
    )
    tags = split_tags(
        st.text_area(
            "Tags / keywords (comma-separated)",
            key="tags",
            height=85,
            on_change=invalidate,
        )
    )
    hashtags = st.text_input(
        "Hashtags (space-separated)", key="hashtags", on_change=invalidate
    ).split()
    st.caption(
        f"Title: {len(title)}/100 • Description: {len(full_description(desc, hashtags).encode('utf-8'))}/5000 bytes • Tags: {tags_cost(tags)}/500"
    )
    errors = validate(title, desc, tags, hashtags)
    score, rules = quality(title, desc, tags, hashtags, keyword)
    st.subheader("03 / SEO quality check")
    left, right = st.columns([1, 2])
    left.metric("Local metadata score", f"{score}/100")
    left.progress(score / 100)
    left.caption(
        "Editorial checklist only; not vidIQ, TubeBuddy, search volume or ranking prediction."
    )
    with right:
        for label, points, ok in rules:
            st.write(("✅" if ok else "○") + f" {label} ({points} pts)")
    if title or desc:
        for error in errors:
            st.warning(error)
        st.download_button(
            "Save metadata JSON",
            json.dumps(
                {
                    "title": title,
                    "description": full_description(desc, hashtags),
                    "tags": tags,
                    "primary_keyword": keyword,
                    "local_quality_score": score,
                },
                ensure_ascii=False,
                indent=2,
            ),
            file_name="rawfact_metadata.json",
            mime="application/json",
        )
    st.subheader("04 / Upload to YouTube")
    cat = st.selectbox(
        "Category",
        ["Education", "Science & Technology", "Entertainment", "People & Blogs"],
        key="category",
    )
    cats = {
        "Education": "27",
        "Science & Technology": "28",
        "Entertainment": "24",
        "People & Blogs": "22",
    }
    audience = st.radio(
        "Is this video made for kids?",
        ["Select audience", "No, not made for kids", "Yes, made for kids"],
        key="audience",
    )
    synthetic = st.radio(
        "Does this video contain realistic altered or synthetic content requiring disclosure?",
        ["Select disclosure", "No", "Yes"],
        key="synthetic",
    )
    st.caption(
        "Choose according to YouTube rules. Clearly unrealistic animation generally does not require altered-content disclosure. [Policy](https://support.google.com/youtube/answer/14328491)"
    )
    channel = st.session_state.get("channel")
    if not channel:
        st.info("Connect YouTube in the sidebar before uploading.")
    else:
        st.text(f"Target channel · {channel['title']} ({channel['id']})")
    reset_review(
        st.session_state,
        (
            digest,
            channel["id"] if channel else None,
            mode,
            day,
            clock,
            shorts,
            title,
            desc,
            keyword,
            tuple(tags),
            tuple(hashtags),
            cat,
            audience,
            synthetic,
        ),
    )
    ready = bool(
        video
        and channel
        and not errors
        and audience != "Select audience"
        and synthetic != "Select disclosure"
        and not date_error
    )
    confirm = st.checkbox(
        "I verified the connected channel, metadata, audience, disclosure, rights and publishing time. Upload this video to YouTube.",
        key="review",
        disabled=not ready,
    )
    blocked = not (ready and confirm)
    if st.button(
        "Upload & schedule on YouTube"
        if mode == "Schedule"
        else "Upload private draft to YouTube",
        type="primary",
        disabled=blocked,
    ):
        status = st.empty()
        bar = st.progress(0.0)
        reserved = False
        try:
            service = get_service()
            actual = channel_info(service)
            if actual["id"] != channel["id"]:
                raise RuntimeError("Channel changed. Reconnect and confirm again.")
            when = schedule_utc(day, clock) if mode == "Schedule" else None
            body = upload_body(
                title,
                desc,
                tags,
                hashtags,
                cats[cat],
                audience.startswith("Yes"),
                synthetic == "Yes",
                when,
                mode,
            )
            if not JOURNAL.reserve(actual["id"], digest, video.name):
                st.warning(
                    "This file already has a receipt or pending attempt. Check history and Studio before retrying."
                )
                st.stop()
            reserved = True
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / ("video" + Path(video.name).suffix.lower())
                p.write_bytes(video.getbuffer())
                status.info("Uploading to YouTube… Keep the app open.")
                result = upload(service, p, body, bar.progress)
            vid = result["id"]
            JOURNAL.record(
                actual["id"],
                digest,
                "uploaded",
                vid,
                "YouTube returned an ID; verifying status.",
            )
            reserved = False
            try:
                actual_status = read_video(service, vid).get("status", {})
            except Exception:  # noqa: BLE001 - treat provider status as unverified
                actual_status = {}
            verified = confirmed_state(actual_status, when)
            if verified == "scheduled":
                JOURNAL.record(actual["id"], digest, "scheduled", vid, when)
                status.success(
                    "YouTube confirmed the requested scheduled timestamp. Check Studio for processing and restrictions."
                )
            elif verified == "private":
                JOURNAL.record(
                    actual["id"], digest, "private", vid, "Private draft confirmed"
                )
                status.success("Private draft uploaded.")
            else:
                JOURNAL.record(
                    actual["id"],
                    digest,
                    "check Studio",
                    vid,
                    "Status unverified. Inspect the video before retrying.",
                )
                status.warning(
                    "Video uploaded, but requested visibility/schedule was not confirmed. Check Studio before closing."
                )
            st.markdown(
                f"[Open video in YouTube Studio](https://studio.youtube.com/video/{vid}/edit)"
            )
        except Exception as e:  # noqa: BLE001 - redact provider-specific failures
            if reserved:
                JOURNAL.record(
                    channel["id"],
                    digest,
                    "uncertain",
                    detail="Upload outcome unknown. Check Studio before retrying.",
                )
            status.error(safe_error(e))
            st.caption(
                "If an upload started, verify in Studio before retrying; do not create duplicates."
            )
with history:
    st.subheader("Local upload receipts")
    records = JOURNAL.history()
    if not records:
        st.info("No upload attempts on this computer yet.")
    for r in records:
        i = (r["channel"], r["digest"], r["updated"])
        with st.expander(f"{r['filename']} • {r['state']} • {r['updated'][:10]}"):
            st.text(r["detail"])
            st.text("Channel: " + r["channel"])
            if r["video_id"]:
                st.markdown(
                    f"[Open in Studio](https://studio.youtube.com/video/{r['video_id']}/edit)"
                )
            if r["state"] in ("uncertain", "pending"):
                checked = st.checkbox(
                    "I checked YouTube Studio and confirmed this video was not uploaded and no upload is running.",
                    key=f"clear{i}",
                )
                if st.button(
                    "Clear pending receipt", key=f"forget{i}", disabled=not checked
                ):
                    JOURNAL.forget(r["channel"], r["digest"])
                    st.rerun()
