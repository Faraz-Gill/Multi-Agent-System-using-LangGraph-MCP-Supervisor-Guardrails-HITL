import streamlit as st
import requests
import uuid

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="TripMate AI - Multi-Agent Travel Planner",
    page_icon="✈️",
    layout="wide"
)

# ==========================================
# API CONFIGURATION
# ==========================================

API_URL = "https://tripmate-ai-backend-wqc7.onrender.com/api/travel"
APPROVAL_API_URL = API_URL.replace("/api/travel", "/api/travel/approval")

# ==========================================
# SESSION STATE
# ==========================================

defaults = {
    "thread_id": f"user_{uuid.uuid4().hex}",
    "messages": [],
    "trip_data": None,
    "pending_approval": False,
    "approval_processed": False,
    "show_feedback": False,
    "pending_message": None,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def new_trip():
    st.session_state.thread_id = f"user_{uuid.uuid4().hex}"
    st.session_state.messages = []
    st.session_state.trip_data = None
    st.session_state.pending_approval = False
    st.session_state.approval_processed = False
    st.session_state.show_feedback = False
    st.session_state.pending_message = None
    st.session_state.pop("revision_feedback", None)


def save_message(role, content):
    st.session_state.messages.append({
        "role": role,
        "content": content
    })


def is_awaiting_approval(data: dict | None) -> bool:
    """Determine whether the workflow is paused waiting for human approval."""
    if not data or st.session_state.approval_processed:
        return False
    if st.session_state.pending_approval or data.get("interrupted", False):
        return True
    # Fallback check if backend returned a draft itinerary awaiting approval
    if data.get("itinerary") and data.get("approved") is None:
        return True
    return False


# ==========================================
# TRAVEL REQUEST
# ==========================================

def process_travel_request(prompt):
    try:
        with st.spinner("✈️ TripMate AI is planning your journey..."):
            response = requests.post(
                API_URL,
                json={
                    "message": prompt,
                    "thread_id": st.session_state.thread_id
                },
                timeout=300
            )
            response.raise_for_status()
            data = response.json()

            if not data.get("success", False):
                st.error("Unable to generate your travel plan.")
                return

            st.session_state.trip_data = data
            st.session_state.approval_processed = False
            st.session_state.show_feedback = False

            awaiting = bool(
                data.get("interrupted", False)
                or (data.get("itinerary") and data.get("approved") is None)
            )
            st.session_state.pending_approval = awaiting

            if awaiting:
                draft_preview = data.get("itinerary") or data.get("answer", "")
                assistant_msg = (
                    "📝 **Draft Itinerary Generated — Awaiting Your Approval**\n\n"
                    f"{draft_preview}\n\n"
                    "---\n"
                    "👉 Use the **Approve Itinerary** or **Request Revision** buttons below to finalize your plan."
                )
            else:
                assistant_msg = data.get(
                    "answer",
                    "Your travel plan has been generated."
                )

            save_message("assistant", assistant_msg)
            st.rerun()

    except requests.exceptions.ConnectionError:
        st.error("Cannot connect to FastAPI backend.")
    except requests.exceptions.Timeout:
        st.error("Request timed out. Please try again.")
    except requests.exceptions.HTTPError as e:
        st.error(f"API Error: {e.response.text}")
    except Exception as e:
        st.error(f"Something went wrong: {str(e)}")


# ==========================================
# HUMAN APPROVAL
# ==========================================

def submit_approval(approved: bool, feedback: str = ""):
    try:
        with st.spinner("⏳ Finalizing your travel plan..."):
            response = requests.post(
                APPROVAL_API_URL,
                json={
                    "thread_id": st.session_state.thread_id,
                    "approved": approved,
                    "feedback": feedback
                },
                timeout=300
            )
            response.raise_for_status()
            data = response.json()

            if not data.get("success", False):
                st.error("Unable to process approval.")
                return

            st.session_state.trip_data = data
            st.session_state.pending_approval = data.get("interrupted", False)
            st.session_state.approval_processed = True
            st.session_state.show_feedback = False
            st.session_state.pop("revision_feedback", None)

            status_badge = "✅ **Itinerary Approved!**" if approved else "🔄 **Itinerary Revised!**"
            final_answer = data.get("answer", "Travel plan updated.")

            save_message(
                "assistant",
                f"{status_badge}\n\n{final_answer}"
            )
            st.rerun()

    except requests.exceptions.ConnectionError:
        st.error("Cannot connect to approval API.")
    except requests.exceptions.Timeout:
        st.error("Approval request timed out.")
    except requests.exceptions.HTTPError as e:
        st.error(f"Approval API Error: {e.response.text}")
    except Exception as e:
        st.error(f"Approval failed: {str(e)}")


# ==========================================
# REUSABLE APPROVAL WIDGET
# ==========================================

def render_approval_panel(data: dict, key_prefix: str = "main"):
    with st.container(border=True):
        st.subheader("👤 Human-in-the-Loop Approval Required")
        st.warning(
            data.get(
                "approval_request",
                "Your draft itinerary is ready for review. Approve it to generate the final polished travel plan, or request revisions."
            )
        )

        col1, col2 = st.columns(2)

        with col1:
            if st.button(
                "✅ Approve Itinerary",
                type="primary",
                use_container_width=True,
                key=f"{key_prefix}_approve_btn"
            ):
                submit_approval(approved=True)

        with col2:
            if st.button(
                "🔄 Request Revision",
                use_container_width=True,
                key=f"{key_prefix}_revise_toggle_btn"
            ):
                st.session_state.show_feedback = not st.session_state.show_feedback
                st.rerun()

        if st.session_state.show_feedback:
            st.divider()
            feedback = st.text_area(
                "📝 What would you like to change?",
                placeholder=(
                    "Example: Reduce hotel expenses, include more sightseeing "
                    "places, and suggest budget-friendly restaurants."
                ),
                key=f"{key_prefix}_revision_feedback"
            )

            if st.button(
                "🚀 Submit Revision & Finalize",
                type="primary",
                use_container_width=True,
                key=f"{key_prefix}_submit_revision_btn"
            ):
                if not feedback.strip():
                    st.warning("Please enter your revision instructions first.")
                else:
                    submit_approval(approved=False, feedback=feedback.strip())


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:
    st.title("✈️ TripMate AI")
    st.caption("Multi-Agent Travel Planning Assistant")

    if st.button("➕ New Trip", use_container_width=True):
        new_trip()
        st.rerun()

    st.divider()

    st.caption("CURRENT THREAD ID")
    st.code(st.session_state.thread_id)

    if st.session_state.trip_data:
        st.caption("WORKFLOW STATUS")
        if is_awaiting_approval(st.session_state.trip_data):
            st.warning("⏸️ Awaiting Approval")
        elif st.session_state.approval_processed:
            st.success("✅ Approved & Finalized")
        else:
            st.info("ℹ️ Completed")

    st.divider()

    st.subheader("⚙️ Powered By")
    st.write("🧠 LangGraph")
    st.write("🔗 LangChain")
    st.write("📊 LangSmith")
    st.write("🔥 Logfire")
    st.write("⚡ Groq")
    st.write("🔎 Tavily MCP")
    st.write("✈️ AviationStack")
    st.write("🌤️ OpenWeather")
    st.write("🐘 PostgreSQL")


# ==========================================
# MAIN HEADER
# ==========================================

st.title("✈️ TripMate AI")
st.caption(
    "Your AI-powered multi-agent travel planner. "
    "Plan trips, explore flights, find hotels, "
    "analyze budgets and generate personalized itineraries."
)
st.divider()


# ==========================================
# WELCOME SCREEN
# ==========================================

if not st.session_state.messages:
    st.subheader("🌍 Where would you like to travel?")
    st.write(
        "Choose a popular destination below or "
        "enter your own travel requirements."
    )

    suggestions = [
        "🇯🇵 Plan a 7-day trip to Japan from Pakistan.",
        "🇲🇾 Plan a 7-day budget trip to Malaysia from Pakistan.",
        "🇹🇷 Plan a 10-day trip to Istanbul, Turkey from Pakistan.",
        "🇦🇪 Plan a 5-day trip to Dubai from Pakistan.",
        "🇲🇻 Plan a honeymoon trip to Maldives from Pakistan.",
        "🇸🇦 Plan a 20-day Umrah trip to Saudi Arabia from Pakistan.",
        "🇬🇧 Plan a 7-day trip to London from Pakistan.",
        "🇹🇭 Plan a 6-day vacation to Thailand from Pakistan."
    ]

    st.markdown("### ✈️ Popular Travel Destinations")
    cols = st.columns(2)

    for i, suggestion in enumerate(suggestions):
        with cols[i % 2]:
            if st.button(
                suggestion,
                key=f"destination_{i}",
                use_container_width=True
            ):
                st.session_state.pending_message = suggestion
                st.rerun()


# ==========================================
# CHAT HISTORY
# ==========================================

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# ==========================================
# CHAT INPUT
# ==========================================

awaiting_now = is_awaiting_approval(st.session_state.trip_data)

user_input = st.chat_input(
    "Approve or revise the draft itinerary below before starting a new message..."
    if awaiting_now
    else "Where would you like to travel?",
    disabled=awaiting_now
)

pending_message = st.session_state.pop("pending_message", None)


# ==========================================
# PROCESS USER MESSAGE
# ==========================================

if user_input or pending_message:
    prompt = user_input or pending_message
    save_message("user", prompt)

    with st.chat_message("user"):
        st.markdown(prompt)

    process_travel_request(prompt)


# ==========================================
# TRAVEL DASHBOARD & APPROVAL CONTROLS
# ==========================================

if st.session_state.trip_data:
    data = st.session_state.trip_data
    st.divider()

    # 1. Show Approval Panel prominently at the TOP when interrupted
    if is_awaiting_approval(data):
        render_approval_panel(data, key_prefix="top")
        st.divider()
    elif st.session_state.approval_processed:
        st.success("🎉 Your itinerary review has been processed and finalized!")

    st.header("🌍 Travel Planning Dashboard")

    # ======================================
    # STATUS METRICS
    # ======================================

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("✈️ Flights", "Available" if data.get("flight_results") else "N/A")
    col2.metric("🏨 Hotels", "Available" if data.get("hotel_results") else "N/A")
    col3.metric("🌤️ Weather", "Available" if data.get("weather_results") else "N/A")
    col4.metric("💰 Budget", "Available" if data.get("budget_results") else "N/A")

    # ======================================
    # TABS
    # ======================================

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📋 Trip Summary",
        "✈️ Flights",
        "🏨 Hotels",
        "🌤️ Weather",
        "💰 Budget",
        "🗺️ Itinerary"
    ])

    with tab1:
        st.subheader("📋 Trip Summary")
        st.markdown(data.get("answer", "No summary available."))
        st.write("**Thread ID:**")
        st.code(st.session_state.thread_id)
        st.write(f"**LLM Calls:** {data.get('llm_calls', 0)}")

    with tab2:
        st.subheader("✈️ Flight Information")
        if data.get("flight_results"):
            st.markdown(data["flight_results"])
        else:
            st.info("Flight information is not available.")

    with tab3:
        st.subheader("🏨 Hotel Suggestions")
        if data.get("hotel_results"):
            st.markdown(data["hotel_results"])
        else:
            st.info("Hotel information is not available.")

    with tab4:
        st.subheader("🌤️ Weather Information")
        if data.get("weather_results"):
            st.markdown(data["weather_results"])
        else:
            st.info("Weather information is not available.")

    with tab5:
        st.subheader("💰 Budget Analysis")
        if data.get("budget_results"):
            st.markdown(data["budget_results"])
        else:
            st.info("Budget information is not available.")

    with tab6:
        st.subheader("🗺️ Travel Itinerary")
        if data.get("itinerary"):
            st.markdown(data["itinerary"])
        else:
            st.info("No itinerary available.")

        if is_awaiting_approval(data):
            st.divider()
            render_approval_panel(data, key_prefix="tab")


# ==========================================
# FOOTER
# ==========================================

st.divider()
st.caption(
    "✈️ TripMate AI | Multi-Agent Travel Planner "
    "Powered by LangGraph, MCP, Groq and PostgreSQL"
)