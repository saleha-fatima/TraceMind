
import streamlit as st

from api_client import (
    check_backend,
    submit_query,
    TraceMindAPIError
)

from components import render_response


st.set_page_config(
    page_title="TraceMind",
    page_icon="🔍",
    layout="wide"
)


EXAMPLE_QUERIES = {

    "GPU Memory Failure": (
        "Investigate GPU memory failures in the "
        "inference API using demonstration logs."
    ),

    "Database Connection Timeout": (
        "Investigate connection timeout errors "
        "in the database service using demonstration logs."
    ),

    "Docker Networking Failure": (
        "Investigate why the backend API cannot "
        "connect to the database using demonstration logs."
    ),

    "Lambda Execution Timeout": (
        "Investigate execution timeout failures "
        "in the video processor using demonstration logs."
    ),

    "PostgreSQL Deadlocks": (
        "How can PostgreSQL deadlocks be prevented?"
    ),

    "FastAPI Async Operations": (
        "What happens when blocking operations "
        "are executed inside an async FastAPI endpoint?"
    ),

    "Missing Evidence Test": (
        "Investigate payment-service failure "
        "for request REQ-9999 using demonstration logs."
    )
}


if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_query" not in st.session_state:
    st.session_state.pending_query = None


@st.cache_data(ttl=30)
def backend_status():

    return check_backend()


def queue_query(query):

    st.session_state.pending_query = query


def clear_chat():

    st.session_state.messages = []
    st.session_state.pending_query = None


with st.sidebar:

    st.title("🔍 TraceMind")

    st.caption(
        "AI-Powered Incident Investigation Copilot"
    )

    st.button(
        "＋ New Chat",
        on_click=clear_chat,
        use_container_width=True,
        type="primary"
    )

    st.divider()

    st.markdown("### Backend Status")

    if backend_status():

        st.success("Backend connected")

    else:

        st.error("Backend unavailable")

    if st.button("Refresh connection"):

        backend_status.clear()

        st.rerun()

    st.divider()

    st.markdown("### Example Queries")

    for label, query in EXAMPLE_QUERIES.items():

        st.button(
            label,
            on_click=queue_query,
            args=(query,),
            use_container_width=True
        )

    st.divider()

    st.markdown("### About TraceMind")

    st.caption(
        "Hybrid Retrieval · Adaptive RAG · "
        "Corrective RAG · Agentic Investigation"
    )

    st.info(
        "This demonstration uses synthetic "
        "incident records and application logs."
    )

    st.caption(
        "Each query is processed independently. "
        "Conversation memory is not enabled."
    )


st.title("Incident Investigation Copilot")

st.caption(
    "Investigate application failures, identify likely "
    "root causes and explore technical documentation."
)


if not st.session_state.messages:

    st.markdown("### What would you like to investigate?")

    col1, col2 = st.columns(2)

    with col1:

        with st.container(border=True):

            st.markdown("#### 🔎 Incident Investigation")

            st.write(
                "Analyze application logs, correlate "
                "events and identify likely root causes."
            )

            st.button(
                "Investigate GPU failure",
                on_click=queue_query,
                args=(
                    EXAMPLE_QUERIES["GPU Memory Failure"],
                ),
                key="welcome_investigation"
            )

    with col2:

        with st.container(border=True):

            st.markdown("#### 📚 Technical Q&A")

            st.write(
                "Get evidence-backed answers from "
                "official technical documentation."
            )

            st.button(
                "Explore PostgreSQL deadlocks",
                on_click=queue_query,
                args=(
                    EXAMPLE_QUERIES["PostgreSQL Deadlocks"],
                ),
                key="welcome_qa"
            )


for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        if message["role"] == "user":

            st.markdown(message["content"])

        elif "error" in message:

            st.error(message["error"])

        else:

            render_response(message["response"])


user_query = st.chat_input(
    "Ask a technical question or investigate an incident..."
)

query = user_query or st.session_state.pending_query

st.session_state.pending_query = None


if query:

    st.session_state.messages.append({

        "role": "user",

        "content": query
    })

    with st.chat_message("user"):

        st.markdown(query)

    with st.chat_message("assistant"):

        try:

            with st.spinner(
                "Analyzing query and gathering evidence..."
            ):

                response = submit_query(query)

            render_response(response)

            st.session_state.messages.append({

                "role": "assistant",

                "response": response
            })

        except TraceMindAPIError as error:

            st.error(str(error))

            st.session_state.messages.append({

                "role": "assistant",

                "error": str(error)
            })

    st.rerun()
