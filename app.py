"""Consumer Scout OS: Streamlit entry point. Run with `streamlit run app.py`."""

from __future__ import annotations

import streamlit as st

from scout import config
from scout.ui import components as ui
from scout.ui.theme import CSS

st.set_page_config(page_title=config.APP_NAME, page_icon=":material/explore:", layout="wide")
st.html(CSS)

START = {
    "home": st.Page("views/home.py", title="Home", icon=":material/home:", default=True),
    "demo": st.Page("views/demo.py", title="Guided Demo", icon=":material/play_circle:"),
    "engine": st.Page("views/engine.py", title="Opportunity Engine", icon=":material/account_tree:"),
}
WORKSPACE = {
    "overview": st.Page("views/overview.py", title="Overview", icon=":material/dashboard:"),
    "radar": st.Page("views/radar.py", title="Opportunity Radar", icon=":material/radar:"),
    "trends": st.Page("views/trends.py", title="Consumer Trends", icon=":material/trending_up:"),
    "companies": st.Page("views/companies.py", title="Company Research", icon=":material/domain:"),
    "thesis": st.Page("views/thesis.py", title="Investment Thesis", icon=":material/description:"),
    "pipeline": st.Page("views/pipeline.py", title="Founder Pipeline", icon=":material/view_kanban:"),
    "settings": st.Page("views/settings.py", title="Settings", icon=":material/settings:"),
}
ui.PAGES.clear()
ui.PAGES.update({**START, **WORKSPACE})
page = st.navigation({"Start": list(START.values()), "Workspace": list(WORKSPACE.values())})

with st.sidebar:
    if "start_demo" in st.session_state:  # set by a page that wants to switch the toggle on
        st.session_state["demo_toggle"] = st.session_state.pop("start_demo")
    st.session_state["demo_mode"] = st.toggle(
        "Demo Mode", key="demo_toggle", help="Uses stored analyses only and switches off live Claude calls."
    )
    blocker = ui.ai_blocker()
    st.caption("Live Claude analysis: " + ("off" if blocker else "ready"))
    st.caption(f"{config.SEED_LABEL}, 22 Dec 2026")

page.run()
