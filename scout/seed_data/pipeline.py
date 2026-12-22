"""Starting pipeline. Stages reflect desk research only: no outreach, meeting or diligence has taken place."""
# Protein Pantry is left out on purpose: the guided demo ends by adding it.
# company: (stage, priority, research status, next step)
PIPELINE = {
    "gladful": ("Priority Watchlist", "High", "In progress", "Test repeat claim against quick-commerce data and customer calls"),
    "firstclub": ("Initial Research", "Medium", "In progress", "Find evidence of one mature store's contribution after wastage"),
    "traya": ("Initial Research", "Medium", "In progress", "Establish completion and refund rates by cohort"),
    "nua": ("Initial Research", "Medium", "Not started", "Locate FY26 filing to verify the growth claim"),
    "phab": ("Initial Research", "Low", "Not started", "Clarify investor relationship and offline sell-through"),
    "knot": ("Discovered", "Low", "Not started", "Compare with why Klydo and Blip stopped"),
    "newme": ("Discovered", "Low", "Not started", "Find FY25 and FY26 filings"),
}
