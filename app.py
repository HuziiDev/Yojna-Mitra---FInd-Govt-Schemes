import os
from html import escape

import streamlit as st

from utils.rag_pipeline import get_llm, get_vectorstore, load_schemes, stream_answer

st.set_page_config(page_title="Yojana Mitra", page_icon="🇮🇳", layout="wide")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Mukta:wght@400;600;800&display=swap');
h1,h2,h3,p,label,button,.hero,.card {font-family:'Mukta',sans-serif !important}
.hero {background:#1F2A6B;color:#fff;border-radius:18px;padding:1.6rem 2rem;
  border-bottom:6px solid;border-image:linear-gradient(90deg,#FF9933 33%,#fff 33% 66%,#138808 66%) 1}
.hero h1 {color:#fff;margin:0;font-size:2.4rem}
.card {background:#fff;border:1px solid #DDE2F0;border-left:4px solid #E8871E;
  border-radius:10px;padding:1rem 1.2rem;margin-bottom:.8rem}
.card small {color:#1B7F4B;font-weight:600}
.stButton button {border-radius:10px}
</style>""", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Preparing the scheme database. The first run takes a minute...")
def load_engine():
    return get_vectorstore(), get_llm()


def ask(text):
    st.session_state.pending = text


if not os.getenv("GROQ_API_KEY"):
    st.error("GROQ_API_KEY is missing. Add it to the .env file, then restart the app.")
    st.stop()

schemes = load_schemes()
store, llm = load_engine()
st.session_state.setdefault("chat", [])

with st.sidebar:
    st.subheader("Quick questions")
    for q in [
        "🌾 I am a small farmer. Which schemes help me?",
        "👩 I am a woman who wants to start a business.",
        "🏠 I need help building a house in a village.",
        "🎓 I am an SC student who needs a scholarship.",
        "💊 I need affordable health insurance.",
        "👴 I want a pension after retirement.",
    ]:
        st.button(q, on_click=ask, args=(q[2:],), width="stretch")
    st.divider()
    left, right = st.columns(2)
    left.metric("Schemes", len(schemes))
    right.metric("Categories", len({s["category"] for s in schemes}))
    if st.button("Clear chat", width="stretch"):
        st.session_state.chat = []
    if st.button("Rebuild database", width="stretch", help="Use after editing schemes.json"):
        with st.spinner("Rebuilding..."):
            get_vectorstore(rebuild=True)
            load_engine.clear()
        st.toast("Database rebuilt")

st.markdown('<div class="hero"><h1>Yojana Mitra</h1>Find government schemes you may be '
            'eligible for. Ask in Hindi or English.</div>', unsafe_allow_html=True)

chat_tab, browse_tab = st.tabs(["💬 Ask", "📋 Browse schemes"])
typed = st.chat_input("e.g. I am a farmer with 2 acres of land. What help can I get?")
question = typed or st.session_state.pop("pending", None)


def show_sources(names):
    if names:
        st.caption("Sources: " + ", ".join(names))


with chat_tab:
    with st.expander("Find schemes for my profile"):
        with st.form("profile"):
            a, b, c = st.columns(3)
            age = a.number_input("Age", 0, 100, 0)
            gender = a.selectbox("Gender", ["Female", "Male", "Other"], index=None)
            job = b.selectbox("Occupation", ["Farmer", "Student", "Self-employed",
                "Daily wage worker", "Government employee", "Private employee",
                "Unemployed", "Homemaker"], index=None)
            area = b.selectbox("Residence", ["Rural", "Urban", "Semi-urban"], index=None)
            caste = c.selectbox("Category", ["General", "OBC", "SC", "ST"], index=None)
            income = c.selectbox("Family income per year", ["Below 1 lakh", "1-2.5 lakh",
                "2.5-5 lakh", "5-10 lakh", "Above 10 lakh"], index=None)
            if st.form_submit_button("Find schemes", type="primary"):
                details = {"Age": age, "Gender": gender, "Occupation": job,
                           "Residence": area, "Category": caste, "Annual income": income}
                profile = ", ".join(f"{k}: {v}" for k, v in details.items() if v)
                if profile:
                    question = f"{profile}. Which schemes am I eligible for?"

    if not st.session_state.chat and not question:
        st.info("Tell me about yourself, or pick a quick question from the sidebar.")

    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            show_sources(msg.get("sources"))

    if question:
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            try:
                with st.spinner("Searching schemes..."):
                    stream, sources = stream_answer(store, llm, question)
                answer = st.write_stream(stream)
                show_sources(sources)
                st.session_state.chat += [
                    {"role": "user", "content": question},
                    {"role": "assistant", "content": answer, "sources": sources},
                ]
            except Exception as e:
                st.error(f"Could not get an answer. Wait a minute and try again. Details: {e}")

with browse_tab:
    categories = sorted({s["category"] for s in schemes})
    chosen = st.selectbox("Category", ["All", *categories])
    search = st.text_input("Search by name").lower()
    shown = [s for s in schemes if chosen in ("All", s["category"]) and search in s["name"].lower()]
    if not shown:
        st.info("No schemes match. Try another name or category.")
    cols = st.columns(2)
    for i, s in enumerate(shown):
        with cols[i % 2]:
            st.markdown(f'<div class="card"><small>{escape(s["category"])}</small>'
                        f'<h4>{escape(s["name"])}</h4><p>{escape(str(s["description"]))}</p>'
                        f'<small>{escape(str(s["benefits"]))}</small></div>',
                        unsafe_allow_html=True)