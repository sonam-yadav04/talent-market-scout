
import json
import re
import uuid
from pathlib import Path
import streamlit as st
from langgraph.types import Command

from app.graph import build_graph


# -------------------------
# Configuration
# -------------------------

OUTPUT_DIR = Path(__file__).resolve().parent / "samples"


@st.cache_resource
def get_graph():
    return build_graph()


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def save_outputs(result, role, location):
    folder_name = slugify(f"{role}-{location}")
    output_path = OUTPUT_DIR / folder_name
    output_path.mkdir(parents=True, exist_ok=True)

    (output_path / "brief.json").write_text(
        json.dumps(result["brief"], indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    (output_path / "brief.md").write_text(
        result["brief_markdown"],
        encoding="utf-8"
    )

    return output_path


# -------------------------
# Page configuration
# -------------------------

st.set_page_config(
    page_title="Talent Market Scout",
    page_icon="🔎",
    layout="wide"
)

st.title("🔎 Talent Market Scout")
st.caption("AI-powered job market research and intelligence")


# -------------------------
# Session state
# -------------------------

if "pending" not in st.session_state:
    st.session_state.pending = None

if "result" not in st.session_state:
    st.session_state.result = None


graph = get_graph()


# -------------------------
# Input form
# -------------------------

st.subheader("Find your target job market")

with st.form("agent_form"):
    col1, col2 = st.columns(2)

    with col1:
        role = st.text_input(
            "Job Role",
            placeholder="e.g. Data Analyst"
        )

    with col2:
        location = st.text_input(
            "Location",
            placeholder="e.g. Bangalore"
        )

    submitted = st.form_submit_button(
        "🚀 Start Market Research",
        use_container_width=True
    )


if submitted:
    if not role.strip() or not location.strip():
        st.error("Please enter both job role and location.")

    else:
        thread_id = str(uuid.uuid4())

        config = {
            "configurable": {
                "thread_id": thread_id
            }
        }

        try:
            with st.spinner("Researching the job market..."):
                result = graph.invoke(
                    {
                        "request": {
                            "role": role.strip(),
                            "location": location.strip()
                        }
                    },
                    config
                )

            st.session_state.result = None

            if "__interrupt__" in result:
                st.session_state.pending = {
                    "thread_id": thread_id,
                    "config": config,
                    "questions": result["__interrupt__"][0].value["questions"],
                    "role": role.strip(),
                    "location": location.strip()
                }
            else:
                st.session_state.result = {
                    "data": result,
                    "role": role.strip(),
                    "location": location.strip()
                }

            st.rerun()

        except Exception as exc:
            st.error(f"Agent execution failed: {exc}")


# -------------------------
# Human-in-the-loop
# -------------------------

if st.session_state.pending:

    pending = st.session_state.pending

    st.divider()
    st.subheader("🤔 Additional Information Required")
    st.write("The agent needs a little more information to continue.")

    with st.form("clarification_form"):

        answers = []

        for index, question in enumerate(pending["questions"]):
            answer = st.text_input(
                question,
                key=f"answer_{pending['thread_id']}_{index}"
            )
            answers.append(answer)

        resume = st.form_submit_button(
            "Submit Answers",
            use_container_width=True
        )

    if resume:
        if not all(answer.strip() for answer in answers):
            st.warning("Please answer all questions.")
        else:
            try:
                with st.spinner("Continuing market research..."):
                    result = graph.invoke(
                        Command(resume=answers),
                        pending["config"]
                    )

                if "__interrupt__" in result:
                    pending["questions"] = (
                        result["__interrupt__"][0].value["questions"]
                    )
                else:
                    st.session_state.result = {
                        "data": result,
                        "role": pending["role"],
                        "location": pending["location"]
                    }
                    st.session_state.pending = None

                st.rerun()

            except Exception as exc:
                st.error(f"Could not resume agent: {exc}")


# -------------------------
# Display final result
# -------------------------

if st.session_state.result:

    completed = st.session_state.result
    result = completed["data"]

    if "brief" not in result:
        st.error("The agent finished without generating a brief.")
    else:
        st.divider()
        st.success("Market research completed!")

        st.subheader(
            f"{completed['role']} — {completed['location']}"
        )

        st.markdown(result["brief_markdown"])

        output_path = save_outputs(
            result,
            completed["role"],
            completed["location"]
        )

        st.success(f"Results saved to: {output_path}")

        st.download_button(
            "⬇️ Download JSON",
            data=json.dumps(
                result["brief"],
                indent=2,
                ensure_ascii=False
            ),
            file_name="brief.json",
            mime="application/json"
        )

        st.download_button(
            "⬇️ Download Markdown",
            data=result["brief_markdown"],
            file_name="brief.md",
            mime="text/markdown"
        )
