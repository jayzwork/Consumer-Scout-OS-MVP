"""Visual tokens and the small amount of CSS Streamlit's theme cannot express."""

INK, MUTED, RULE, NAVY, ACCENT = "#1b2430", "#5b6675", "#dde2e8", "#101a2e", "#1d4fa8"
# Categorical slots, checked for colour-blind separation. Always paired with text labels.
SERIES = ["#257de0", "#f47230", "#00b894"]
GRID = "#e8ecf0"

CSS = """
<style>
.block-container {padding-top: 2.2rem; padding-bottom: 4rem; max-width: 1320px;}
[data-testid="stSidebar"] {min-width: 232px; max-width: 232px;}
[data-testid="stSidebarNav"] span {font-size: .86rem;}
h1 {letter-spacing: -.015em; padding: 0 0 .15rem 0 !important;}
h2, h3 {letter-spacing: -.005em;}
.cs-sub {color: #5b6675; font-size: .95rem; max-width: 76ch; margin: 0 0 .4rem 0; line-height: 1.5;}
.cs-label {color: #5b6675; font-size: .78rem; font-weight: 550; margin-bottom: .1rem;}
.cs-meta {color: #5b6675; font-size: .8rem; line-height: 1.5;}
[data-testid="stHtml"] a {color: #1d4fa8; text-decoration: none;}
[data-testid="stHtml"] a:hover {text-decoration: underline;}
.cs-body {font-size: .92rem; line-height: 1.55; max-width: 78ch; overflow-wrap: anywhere;}
.cs-title {font-weight: 600; font-size: .95rem; line-height: 1.4; overflow-wrap: anywhere;}
.cs-kpi b {display: block; font-size: 1.7rem; font-weight: 620; line-height: 1.15; font-variant-numeric: tabular-nums;}
.cs-kpi span {color: #5b6675; font-size: .8rem;}
.cs-tag {display: inline-block; font-size: .74rem; font-weight: 550; padding: .06rem .42rem; border-radius: 3px;
  background: #eef1f5; color: #3c4857; margin: 0 .3rem .15rem 0; white-space: nowrap; line-height: 1.5;}
.cs-tag.good {background: #e3f3ec; color: #11573d;} .cs-tag.warn {background: #fbf0db; color: #7a4a06;}
.cs-tag.bad {background: #fae7e5; color: #8c2a20;} .cs-tag.info {background: #e5edfa; color: #1b4488;}
.cs-tag.open {background: #fff; color: #5b6675; box-shadow: inset 0 0 0 1px #cfd6de;}
.cs-claims {list-style: none; margin: .3rem 0 .6rem 0 !important; padding: 0 !important;}
.cs-claims li {padding: .42rem 0; border-top: 1px solid #edf0f3; font-size: .89rem; line-height: 1.5;
  overflow-wrap: anywhere; margin: 0 !important;}
.cs-claims li:first-child {border-top: 0;}
.cs-ref {font-size: .74rem; font-variant-numeric: tabular-nums; color: #1d4fa8 !important; margin-left: .25rem;
  text-decoration: none; border-bottom: 1px dotted #9db3d6;}
.cs-ref.plain {color: #5b6675 !important;}
.cs-list {margin: .2rem 0 .6rem 0; padding-left: 1.1rem; font-size: .9rem; line-height: 1.55;}
.cs-list li {margin: .12rem 0;}
.cs-dl {display: grid; grid-template-columns: minmax(120px, 180px) 1fr; gap: 0; font-size: .89rem;
  margin: .2rem 0 .8rem 0 !important; padding: 0 !important;}
.cs-dl dt {color: #5b6675; padding: .42rem .8rem .42rem 0; border-top: 1px solid #edf0f3; margin: 0 !important; font-weight: 400;}
.cs-dl dd {margin: 0 !important; padding: .42rem 0; border-top: 1px solid #edf0f3; line-height: 1.5; overflow-wrap: anywhere;}
.cs-scroll {overflow-x: auto; margin: .2rem 0 .8rem 0;}
.cs-table {width: 100%; border-collapse: collapse; font-size: .87rem; line-height: 1.45;}
.cs-table th {text-align: left; font-weight: 550; color: #5b6675; font-size: .78rem; border: 0;
  border-bottom: 1px solid #cfd6de; padding: .35rem .7rem .35rem 0; vertical-align: bottom;}
.cs-table td {border: 0; border-bottom: 1px solid #edf0f3; padding: .5rem .7rem .5rem 0; vertical-align: top;}
.cs-table td.n, .cs-table th.n {text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap;}
.cs-bar {height: 6px; background: #e8ecf0; border-radius: 2px; min-width: 70px; margin-top: .42rem;}
.cs-bar i {display: block; height: 6px; background: #1d4fa8; border-radius: 2px;}
.cs-note {border: 1px solid #dde2e8; background: #f8f9fb; border-radius: 4px; padding: .6rem .8rem; font-size: .86rem;
  line-height: 1.5; color: #3c4857; margin: .2rem 0 .8rem 0;}
.cs-hero {background: #101a2e; color: #e9edf6; border-radius: 6px; padding: 3rem 2.6rem 2.4rem; margin-bottom: 1.1rem;}
.cs-hero h1 {color: #fff !important; font-size: 2.35rem !important; font-weight: 650; margin: 0 0 .5rem 0; line-height: 1.15;}
.cs-hero p {color: #c3cde0; font-size: 1.05rem; max-width: 62ch; margin: 0; line-height: 1.55;}
.cs-hero .tagline {color: #fff; font-size: 1.15rem; font-weight: 500; margin-bottom: .5rem;}
.cs-flow {display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 0; margin: .4rem 0 1.2rem 0;
  border-top: 2px solid #101a2e;}
.cs-flow div {padding: .7rem .8rem .2rem 0;} .cs-flow b {display: block; font-size: .92rem; font-weight: 600;}
.cs-flow span {color: #5b6675; font-size: .82rem; line-height: 1.45; display: block; margin-top: .15rem;}
@media (max-width: 900px) {.block-container {padding-top: 3.8rem;} .cs-flow {grid-template-columns: repeat(2, minmax(0, 1fr));}
  .cs-hero {padding: 2rem 1.3rem;} .cs-hero h1 {font-size: 1.75rem !important;}
  .cs-dl {grid-template-columns: 1fr;} .cs-dl dd {border-top: 0; padding-top: 0;}}
/* record links read as links, not buttons */
.stButton button[kind="tertiary"] {padding: 0; min-height: 0; text-align: left; justify-content: flex-start; color: #1d4fa8;}
.stButton button[kind="tertiary"]:hover {text-decoration: underline;}
.stButton button[kind="tertiary"] p {font-weight: 550; text-align: left;}
/* tighter rhythm inside bordered cards */
[data-testid="stVerticalBlock"] [data-testid="stVerticalBlock"] {gap: .55rem;}
/* the pipeline board scrolls sideways instead of squeezing seven columns */
.st-key-board {overflow-x: auto; padding-bottom: .6rem;}
.st-key-board > div > [data-testid="stHorizontalBlock"], 
.st-key-board > [data-testid="stHorizontalBlock"] {min-width: 1240px; flex-wrap: nowrap;}
</style>
"""

TONE = {
    # momentum
    "Accelerating": "good",
    "Emerging": "info",
    "Established": "",
    "Declining": "bad",
    # confidence, severity and priority
    "High confidence": "good",
    "Medium confidence": "warn",
    "Low confidence": "bad",
    # conclusions
    "High Priority for Further Evaluation": "good",
    "Interesting, Requires Validation": "info",
    "Monitor": "warn",
    "Pass": "bad",
    # evidence
    "verified_fact": "good",
    "source_supported": "info",
    "interpretation": "",
    "assumption": "warn",
    "unknown": "open",
    # fit
    "Early-stage fit": "info",
    "Growth stage": "",
    "Comparable only": "open",
    "Direct": "good",
    "Adjacent": "info",
    "Weak": "open",
}
