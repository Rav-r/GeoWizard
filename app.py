import json
from pathlib import Path

import streamlit as st

DIR = Path(__file__).parent / "data"
Gscroll = DIR / "results.json"

st.set_page_config(page_title="GeoWizard", page_icon="🌍", layout="wide")
st.title("🌍 GeoWizard — Web Research & Extraction AI Agent")
tab1, tab2 = st.tabs(["🌍 Country Knowledge Base", "⚙️ Engineering Decisions"])

with tab1:

    results = json.loads(Gscroll.read_text(encoding="utf-8"))
    st.download_button(
        label="Download results.json",
        data=Gscroll.read_text(encoding="utf-8"),
        file_name="results.json",
        mime="application/json",
    )

    search = st.text_input("Search country").lower()

    continent_list = ["All"]
    for name, data in results.items():
        if data["continent"] not in continent_list:
            continent_list.append(data["continent"])

    selected_continent = st.selectbox("Filter by continent", continent_list)

    filtered = []
    for name, data in results.items():
        if search and search not in name.lower():
            continue
        if selected_continent != "All" and data["continent"] != selected_continent:
            continue
        filtered.append(data)

    st.write(f"Showing **{len(filtered)}** of **{len(results)}** countries")

    cols = st.columns(3)
    for idx, country in enumerate(filtered):
        with cols[idx % 3]:
            with st.container(border=True):
                st.subheader(f"{country['name']} ({country['continent']})")
                st.write(f"**Capital:** {country['capital']}")
                st.write(f"**Currency:** {country['currency']}")
                st.write(f"**Language:** {country['language']}")
                st.write(f"**Religion:** {country['religion']}")
                st.write(f"**Government:** {country['government']}")
                st.write(f"**HDI:** {country['hdi']}")
                st.write(f"**Known for:** {country['known_for']}")
                st.write(f"**Invention:** {country['invention']}")

with tab2:
    st.subheader("System Architecture")
    st.code("countries.world (BeautifulSoup) -> Gap Detector -> Tavily Search (Missing Only) -> OmniRoute (fill-first Combo) -> results.json")

    st.subheader("Key Engineering Trade-Offs")
    st.markdown("""
    - **Conditional Tool Routing (Cost & Latency):** Instead of running 8 web searches per country (~1,560 calls), deterministic gap detection extracts structured sidebar facts first and triggers Tavily searches *only* for missing fields.
    - **Deterministic HTML Parsing vs. AI Extraction:** Replaced generic AI page extraction on templated pages with `BeautifulSoup` sidebar parsing—capturing sidebar components that readability parsers dropped while cutting prompt size by ~80%.
    - **Multi-Provider Model Orchestration:** Routed LLM parsing through an OmniRoute `fill-first` combo across **Groq**, **Gemini**, **OpenRouter**, and **Cohere** to handle model deprecations and daily token caps with zero code changes.
    - **Idempotent Checkpointing:** Writes validated UTF-8 JSON incrementally after each country so interrupted runs resume cleanly without duplicate API spend.
    """)
