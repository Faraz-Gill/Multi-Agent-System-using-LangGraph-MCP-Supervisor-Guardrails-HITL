import os
import requests
import streamlit as st

API_BASE_URL = os.getenv("BACKEND_API_URL", "https://tripmate-ai-backend-wqc7.onrender.com/").rstrip("/")
API_TIMEOUT = 180

st.set_page_config(
    page_title="TripMate AI — Travel Planner",
    page_icon="✈️",
    layout="wide",
)


# ==========================================
# SESSION STATE INITIALIZATION
# ==========================================
def _init_state():
    defaults = {
        "thread_id": None,
        "messages": [],  # list of {"role": "user" | "assistant", "content": str, "meta": dict}
        "pending_approval": False,
        "draft_payload": None,
        "submitting": False,
        "example_prompt": None,  # <-- FIX: initialize so it's always defined
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


_init_state()


# ==========================================
# API HELPERS
# ==========================================
def start_travel_plan(message: str, thread_id: str | None) -> dict:
    payload = {"message": message}
    if thread_id:
        payload["thread_id"] = thread_id

    resp = requests.post(
        f"{API_BASE_URL}/api/travel",
        json=payload,
        timeout=API_TIMEOUT,
    )
    resp.raise_for_status()
    return resp.json()


def resume_travel_plan(thread_id: str, approved: bool, feedback: str = "") -> dict:
    resp = requests.post(
        f"{API_BASE_URL}/api/travel/resume",
        json={
            "thread_id": thread_id,
            "approved": approved,
            "feedback": feedback,
        },
        timeout=API_TIMEOUT,
    )
    resp.raise_for_status()
    return resp.json()


def _render_specialist_tabs(data: dict):
    """Show optional specialist outputs when available."""
    has_any = any(
        bool(data.get(k))
        for k in ("flight_results", "hotel_results", "weather_results", "budget_results")
    )
    if not has_any:
        return

    with st.expander("Specialist Agent Details", expanded=False):
        tabs = st.tabs(["Flights", "Hotels", "Weather", "Budget"])
        with tabs[0]:
            st.markdown(data.get("flight_results") or "_No flight details returned._")
        with tabs[1]:
            st.markdown(data.get("hotel_results") or "_No hotel details returned._")
        with tabs[2]:
            st.markdown(data.get("weather_results") or "_No weather details returned._")
        with tabs[3]:
            st.markdown(data.get("budget_results") or "_No budget details returned._")


def _reset_session():
    st.session_state.thread_id = None
    st.session_state.messages = []
    st.session_state.pending_approval = False
    st.session_state.draft_payload = None
    st.session_state.submitting = False
    st.session_state.example_prompt = None


def _extract_error(exc: Exception) -> str:
    """Return a useful error string, preferring the backend's response body."""
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        try:
            return f"HTTP {exc.response.status_code}: {exc.response.text}"
        except Exception:
            return f"HTTP {exc.response.status_code}"
    return str(exc)


# ==========================================
# SIDEBAR
# ==========================================
with st.sidebar:
    st.title("✈️ TripMate AI")
    st.caption("Multi-Agent Planner with Human Approval")

    st.markdown(
        f"### :blue[🧵 Active Thread:] "
        f":green[`{st.session_state.thread_id or 'Not started yet'}`]"
    )

    # FIX: reflect the submitting state too
    if st.session_state.submitting:
        status = ":blue[🔵 Working...]"
    elif st.session_state.pending_approval:
        status = ":orange[🟡 Awaiting Approval]"
    else:
        status = ":green[🟢 Ready]"
    st.markdown(f"### :blue[📌 Status:] {status}")

    if st.button(
        "🔄 New Trip / Reset",
        use_container_width=True,
        disabled=st.session_state.submitting,
        type="primary",
    ):
        _reset_session()
        st.rerun()

    st.markdown("---")
    st.markdown("## :blue[🌩️ Powered By]")

    st.markdown("- 💹 LangGraph")
    st.markdown("- ❄️ LangSmith")
    st.markdown("- ⚡ Groq")
    st.markdown("- Ⓜ️ MCP")  # FIX: removed duplicate entry
    st.markdown("- 🔒 Guardrails")
    st.markdown("- 👱 HITL")
    st.markdown("- 🔥 Logfire")

    st.text_input(
        "Backend URL",
        value=API_BASE_URL,
        disabled=True,
        help="Set BACKEND_API_URL environment variable to change.",
    )


# ==========================================
# MAIN HEADER & HISTORY
# ==========================================
st.title("✈️ TripMate AI MultiAgent System")
st.write(
    "Describe your trip. TripMate will research options, draft an itinerary, "
    "and pause for your approval before generating the final plan."
)

st.markdown("### Try an example trip")
example_col1, example_col2 = st.columns(2)
with example_col1:
    if st.button(
        "Plan a 7-day trip to Japan from Pakistan",
        use_container_width=True,
        disabled=st.session_state.pending_approval or st.session_state.submitting,
    ):
        st.session_state.example_prompt = (
            "Plan a 7-day trip to Japan from Pakistan. Include flight options, "
            "hotel recommendations, a day-by-day itinerary, weather, and an estimated budget."
        )
        st.rerun()
with example_col2:
    if st.button(
        "Plan a 7-day trip to Turkey from Pakistan",
        use_container_width=True,
        disabled=st.session_state.pending_approval or st.session_state.submitting,
    ):
        st.session_state.example_prompt = (
            "Plan a 7-day trip to Turkey from Pakistan. Include flight options, "
            "hotel recommendations, a day-by-day itinerary, weather, and an estimated budget."
        )
        st.rerun()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and msg.get("meta"):
            _render_specialist_tabs(msg["meta"])


# ==========================================
# HUMAN-IN-THE-LOOP APPROVAL PANEL
# ==========================================
if st.session_state.pending_approval and st.session_state.draft_payload:
    draft = st.session_state.draft_payload
    active_thread = draft.get("thread_id") or st.session_state.thread_id

    st.divider()
    st.subheader("Human Review Required")
    st.info(
        draft.get("approval_request")
        or "Please review the draft itinerary below. Approve it to finalize or enter feedback to revise."
    )

    draft_text = draft.get("itinerary") or draft.get("answer") or ""
    st.markdown("### Draft Itinerary")
    st.markdown(draft_text)
    _render_specialist_tabs(draft)

    feedback_text = st.text_area(
        "Revision Feedback (required only if requesting changes)",
        key=f"feedback_input_{active_thread}",
        placeholder=(
            "Example: Make Day 2 more budget-friendly, swap morning museums for "
            "walking tours, and keep hotel near central station."
        ),
        height=100,
        disabled=st.session_state.submitting,
    )

    col_approve, col_revise = st.columns(2)

    with col_approve:
        approve_clicked = st.button(
            "✅ Approve Plan",
            type="primary",
            use_container_width=True,
            disabled=st.session_state.submitting,
        )

    with col_revise:
        revise_clicked = st.button(
            "✏️ Request Revision",
            use_container_width=True,
            disabled=st.session_state.submitting,
        )

    if approve_clicked:
        if not active_thread:
            st.error("Missing thread_id. Cannot resume workflow.")
        else:
            st.session_state.submitting = True
            try:
                with st.spinner("Approving itinerary and generating final plan..."):
                    final_data = resume_travel_plan(
                        thread_id=active_thread,
                        approved=True,
                        feedback="",
                    )

                st.session_state.thread_id = final_data.get("thread_id", active_thread)
                st.session_state.pending_approval = bool(
                    final_data.get("requires_approval", False)
                )
                st.session_state.draft_payload = (
                    final_data if st.session_state.pending_approval else None
                )
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": final_data.get("answer", ""),
                        "meta": final_data,
                    }
                )
            except Exception as exc:
                st.error(f"Approval failed: {_extract_error(exc)}")
            finally:
                st.session_state.submitting = False
                st.rerun()

    if revise_clicked:
        cleaned_feedback = (feedback_text or "").strip()
        if not active_thread:
            st.error("Missing thread_id. Cannot resume workflow.")
        elif not cleaned_feedback:
            st.warning("Please enter revision feedback before requesting changes.")
        else:
            st.session_state.submitting = True
            try:
                with st.spinner("Applying your feedback and revising the plan..."):
                    revised_data = resume_travel_plan(
                        thread_id=active_thread,
                        approved=False,
                        feedback=cleaned_feedback,
                    )

                st.session_state.thread_id = revised_data.get("thread_id", active_thread)
                st.session_state.pending_approval = bool(
                    revised_data.get("requires_approval", False)
                )
                st.session_state.draft_payload = (
                    revised_data if st.session_state.pending_approval else None
                )
                st.session_state.messages.append(
                    {
                        "role": "user",
                        "content": f"**Revision requested:** {cleaned_feedback}",
                        "meta": {},
                    }
                )
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": revised_data.get("answer", ""),
                        "meta": revised_data,
                    }
                )
            except Exception as exc:
                st.error(f"Revision failed: {_extract_error(exc)}")
            finally:
                st.session_state.submitting = False
                st.rerun()


# ==========================================
# INPUT RESOLUTION (example prompt OR chat input)
# ==========================================
# FIX: consume example_prompt so the example buttons actually trigger a request
prompt = None
if st.session_state.example_prompt:
    prompt = st.session_state.example_prompt
    st.session_state.example_prompt = None
else:
    prompt = st.chat_input(
        "Approve or revise the draft above first..."
        if st.session_state.pending_approval
        else "Where would you like to travel? (e.g., 20 days Umrah trip to Saudi from Pakistan under 5 lakh)",
        disabled=st.session_state.pending_approval or st.session_state.submitting,
    )

if prompt and prompt.strip():
    user_msg = prompt.strip()
    st.session_state.submitting = True
    st.session_state.messages.append({"role": "user", "content": user_msg, "meta": {}})

    try:
        with st.spinner("Planning your trip and preparing a draft..."):
            data = start_travel_plan(
                message=user_msg,
                thread_id=st.session_state.thread_id,
            )

        st.session_state.thread_id = data.get("thread_id")
        requires_approval = bool(data.get("requires_approval", False))
        st.session_state.pending_approval = requires_approval
        st.session_state.draft_payload = data if requires_approval else None

        if not requires_approval:
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": data.get("answer", ""),
                    "meta": data,
                }
            )
    except Exception as exc:
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": f"Request failed: {_extract_error(exc)}",
                "meta": {},
            }
        )
    finally:
        st.session_state.submitting = False
        st.rerun()