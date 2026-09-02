"""Lightweight Streamlit chat UI for manually testing retrieval + generation
(Phases 2-3). Pulled forward from Phase 5 as a testing tool only - no
retrieval/generation logic lives here, it only calls RetrievalPipeline.build()
and generate_answer(), both already built and tested.
"""

from __future__ import annotations

import os
import uuid

import streamlit as st

from brokerage_assistant.config.loader import load_config
from brokerage_assistant.generation.generate import generate_answer
from brokerage_assistant.retrieval.pipeline import RetrievalPipeline
from brokerage_assistant.schemas.answer import GroundedAnswer

st.set_page_config(page_title="Brokerage Rules Assistant (Testing UI)", layout="wide")


@st.cache_resource
def _load_pipeline() -> RetrievalPipeline:
    return RetrievalPipeline.build()


def _new_conversation() -> None:
    conversation_id = str(uuid.uuid4())
    st.session_state.conversations[conversation_id] = {"title": "New conversation", "messages": []}
    st.session_state.current_id = conversation_id


def _init_state() -> None:
    if "conversations" not in st.session_state:
        st.session_state.conversations = {}
    if "current_id" not in st.session_state or st.session_state.current_id not in st.session_state.conversations:
        _new_conversation()


def _render_answer(answer: GroundedAnswer) -> None:
    if answer.abstained:
        st.warning(answer.answer, icon="⚠️")
        st.caption("Confidence: none (abstained)")
        return

    st.markdown(answer.answer)
    with st.container(border=True):
        st.markdown("**Citations:**")
        for citation in answer.citations:
            st.markdown(
                f"- `{citation.doc_id} / {citation.clause_id}` - "
                f"{citation.doc_title}: {citation.clause_title}"
            )
        if answer.applicable_clause:
            st.markdown(f"**Applicable clause:** {answer.applicable_clause}")
        if answer.threshold_or_timeline:
            st.markdown(f"**Threshold/timeline:** {answer.threshold_or_timeline}")
        if answer.required_action:
            st.markdown(f"**Required action:** {answer.required_action}")
        st.caption(f"Confidence: {answer.confidence}")


def main() -> None:
    _init_state()

    with st.sidebar:
        st.header("Conversations")
        if st.button("+ New Conversation", use_container_width=True):
            _new_conversation()
            st.rerun()
        st.divider()
        for conv_id, conv in reversed(list(st.session_state.conversations.items())):
            if st.button(conv["title"], key=f"conv_{conv_id}", use_container_width=True):
                st.session_state.current_id = conv_id
                st.rerun()

    st.title("Brokerage Rules & Trading Policy Assistant")
    st.caption("Manual testing UI, pulled forward from Phase 5 - not the formal interface deliverable.")

    if not os.environ.get("GOOGLE_API_KEY"):
        st.error(
            "GOOGLE_API_KEY is not set. Add it to .env before asking a question, "
            "or generation will fail and every answer will abstain.",
            icon="🔑",
        )

    conversation = st.session_state.conversations[st.session_state.current_id]

    for message in conversation["messages"]:
        with st.chat_message(message["role"]):
            if message["role"] == "assistant":
                _render_answer(message["answer"])
            else:
                st.markdown(message["content"])

    question = st.chat_input(
        "Ask about trading rules, margin/F&O, settlement, account terms, or fees..."
    )
    if question:
        conversation["messages"].append({"role": "user", "content": question})
        if conversation["title"] == "New conversation":
            conversation["title"] = question[:50] + ("..." if len(question) > 50 else "")

        with st.chat_message("user"):
            st.markdown(question)

        pipeline = _load_pipeline()
        config = load_config()
        with st.chat_message("assistant"):
            with st.spinner("Retrieving and generating..."):
                answer = generate_answer(question, pipeline, config)
            _render_answer(answer)

        conversation["messages"].append(
            {"role": "assistant", "content": answer.answer, "answer": answer}
        )


if __name__ == "__main__":
    main()
