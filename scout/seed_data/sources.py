"""Source register. Each entry: title, publisher, url, publication date (or None), access level.

Everything here was retrieved on RETRIEVED. `access` records honestly how each page was seen.
"""
RETRIEVED = "2026-12-22"
_E = "https://entrackr.com/"
_I = "https://inc42.com/"


def _e(title, path, day, access="full_article"):
    return (title, "Entrackr", _E + path, day, access)


SOURCES = {
    # Food and beverage
    "twt_seriesd": _e("The Whole Truth raises $51 Mn in Series D funding", "news/the-whole-truth-raises-51-mn-in-series-d-funding-11074658", "2026-02-04"),
    "twt_fy25": _e("The Whole Truth records 3.3x revenue growth to Rs 216 Cr in FY25", "fintrackr/the-whole-truth-records-33x-revenue-growth-to-rs-216-cr-in-fy25-11032738", "2026-01-27"),
    "pp_seed": _e("Protein Pantry raises Rs 9 Cr in seed round led by Sharrp Ventures", "news/protein-pantry-raises-rs-9-cr-in-seed-round-led-by-sharrp-ventures-12562391", "2026-09-22"),
    "pp_blog": ("High Protein Vegetarian Food in India: Why Protein Pantry's Soya Chaap", "Protein Pantry", "https://proteinpantry.in/blogs/articles/high-protein-vegetarian-food-in-india-why-protein-pantrys-soya-chaap-changes-the-math", None, "search_summary"),
    "phab_round": _e("Protein snack brand Phab raises $4 Mn in pre-Series A round", "snippets/protein-snack-brand-phab-raises-4-mn-in-pre-series-a-round-11904455", "2026-06-03"),
    "gladful_ys": ("Beyond protein cookies: How Gladful found its market in children’s tiffin boxes", "YourStory", "https://yourstory.com/2026/12/gladful-healthy-kids-tiffin-food-startup", "2026-12-22", "rss_entry"),
    "gladful_round": _e("Gladful raises Rs 8 Cr led by Eternal Capital", "snippets/gladful-raises-rs-8-cr-led-by-eternal-capital-9631040", "2025-08-06"),
    "su_inc42": ("How Ranveer Singh & Nikunj Biyani Are Turning India’s Snack Habit Into A Protein Revolution", "Inc42", _I + "startups/how-ranveer-singh-nikunj-biyani-are-turning-indias-snack-habit-into-a-protein-revolution-with-superyou", "2025-02-09", "full_article"),
    "su_seriesb": ("Ranveer Singh-co-founded SuperYou, raises Rs 63 cr in Series B led by V3 Ventures and Rainmatter", "BestMediaInfo", "https://bestmediainfo.com/mediainfo/mediainfo-marketing/ranveer-singh-co-founded-superyou-raises-rs-63-cr-in-series-b-led-by-v3-ventures-and-rainmatter-10930129", None, "search_summary"),
    "su_wafers": ("Protein wafers collection", "SuperYou", "https://superyou.in/collections/protein-wafers", None, "search_summary"),
    "farm_fy25": _e("Farmley nears Rs 400 Cr revenue in FY25, losses under control", "fintrackr/farmley-nears-rs-400-cr-revenue-in-fy25-losses-under-control-10947441", "2025-12-26"),
    "farm_report": _e("Farmley unveils healthy snacking trends report at IHSS 2026", "event/farmley-unveils-healthy-snacking-trends-report-at-ihss-2026-12133021", "2026-07-03"),
    "yoga_itc": _e("ITC completes 100% acquisition of Yoga Bar parent Sproutlife", "news/itc-completes-100-acquisition-of-yoga-bar-parent-sproutlife-12589846", "2026-09-29"),
    "beast": _e("D2C nutrition brand BeastLife raises Rs 20 Cr at Rs 320 Cr valuation", "snippets/d2c-nutrition-brand-beastlife-raises-rs-20-cr-at-rs-320-cr-valuation-11442544", "2026-04-01"),
    "troovy": _e("Fireside Ventures leads Rs 100 Cr Series B round in snack brand Troovy", "news/fireside-ventures-leads-rs-100-cr-series-b-round-in-snack-brand-troovy-12755228", "2026-10-27"),
    "kids_inc42": ("Kids’ Nutrition Brands Face A Familiar Struggle", "Inc42", _I + "features/kids-nutrition-brands-face-a-familiar-struggle/", "2026-09-15", "full_article"),
    "mospi": ("Press note: Nutritional Intake in India", "Ministry of Statistics and Programme Implementation", "https://mospi.gov.in/sites/default/files/press_release/press_note_Nutritional%20Intake%20in%20India_02072025.pdf", "2025-07-02", "search_summary"),
    # Personal care and wellness
    "fox_fy26": _e("Foxtale’s income nearly doubles to Rs 400 Cr in FY26; losses narrow 10%", "fintrackr/foxtales-income-nearly-doubles-to-rs-400-cr-in-fy26-losses-narrow-10-12844924", "2026-11-27"),
    "inn_fy26": _e("Innovist revenue surges 2.8X to Rs 686 Cr in FY26; profit grows 87%", "fintrackr/innovist-revenue-surges-28x-to-rs-686-cr-in-fy26-profit-grows-87-12692182", "2026-10-20"),
    "inn_loreal": _e("L’Oréal acquires majority stake in Bare Anatomy parent Innovist", "news/loréal-acquires-majority-stake-in-bare-anatomy-parent-innovist-12050221", "2026-06-18"),
    "min_fy26": _e("HUL-owned Minimalist nears Rs 700 Cr income in FY26; posts Rs 26 Cr PAT", "fintrackr/hul-owned-minimalist-nears-rs-700-cr-income-in-fy26-posts-rs-26-cr-pat-12267525", "2026-08-17"),
    "oziva": _e("Oziva spends Rs 246 Cr on marketing for Rs 463 Cr revenue in FY26", "fintrackr/oziva-spends-rs-246-cr-on-marketing-for-rs-463-cr-revenue-in-fy26-12574318", "2026-09-25"),
    "wbn": _e("Wellbeing Nutrition’s revenue doubles to Rs 244 Cr in FY26", "fintrackr/wellbeing-nutritions-revenue-doubles-to-rs-244-cr-in-fy26-losses-widen-to-rs-92-cr-12694922", "2026-10-21"),
    "traya_c": _e("Traya raises $54 Mn from Verlinvest in Series C round", "news/traya-raises-54-mn-from-verlinvest-in-series-c-round-12936072", "2026-12-22"),
    "traya_fy26": _e("Traya nears Rs 600 Cr revenue in FY26, posts Rs 29 Cr loss", "fintrackr/traya-nears-rs-600-cr-revenue-in-fy26-posts-rs-30-cr-loss-12767776", "2026-10-30"),
    "traya_trust": ("traya.health Reviews", "Trustpilot", "https://www.trustpilot.com/review/traya.health", None, "search_summary"),
    "traya_complaints": ("Traya Health Complaints & Reviews", "ConsumerComplaints.in", "https://www.consumercomplaints.in/bycompany/traya-health-a637412.html", None, "search_summary"),
    "traya_refund": ("Money-back policy", "Traya", "https://traya.health/pages/money-back-policy", None, "search_summary"),
    "nua_c": _e("Women’s wellness brand Nua raises $50 Mn led by Peak XV, Filter Capital", "news/womens-wellness-brand-nua-raises-50-mn-led-by-peak-xv-filter-capital-12501195", "2026-09-07"),
    "ultra_round": _e("Ultrahuman raises $70 Mn from Qualcomm, Alpha Wave, Nexus and others", "news/ultrahuman-raises-70-mn-from-qualcomm-alpha-wave-nexus-and-others-12489004", "2026-09-03"),
    "ultra_fy25": _e("Ultrahuman reports Rs 565 Cr revenue and Rs 73 Cr profit in FY25", "fintrackr/ultrahuman-reports-rs-565-cr-revenue-and-rs-73-cr-profit-in-fy25-10485974", "2025-09-22"),
    # Fashion
    "sni_fy26": _e("Snitch revenue grows 68% to Rs 835 Cr in FY26; posts Rs 27 Cr loss", "fintrackr/snitch-revenue-grows-68-to-rs-835-cr-in-fy26-posts-rs-27-cr-loss-12778648", "2026-11-03"),
    "sni_berry": _e("Snitch acquires Berrylush to enter women's fashion segment", "snippets/snitch-acquires-berrylush-to-enter-womens-fashion-segment-12204386", "2026-07-28"),
    "newme_b": _e("Fast Fashion brand Newme to raise $12 Mn at $112 Mn valuation", "news/fast-fashion-brand-newme-to-raise-12-mn-at-112-mn-valuation-10819820", "2025-11-28"),
    "giva_round": _e("GIVA raises over $100 Mn in funding round led by Multiples PE", "news/giva-raises-over-100-mn-in-funding-round-led-by-multiples-pe-12779542", "2026-11-03"),
    "giva_fy25": _e("GIVA’s revenue jumps 89% to Rs 518 Cr in FY25", "fintrackr/givas-revenue-jumps-89-to-rs-518-cr-in-fy25-11103039", "2026-02-13"),
    "tigc": _e("D2C fashion brand The Indian Garage Co growth tapers down in FY26", "fintrackr/d2c-fashion-brand-the-indian-garage-co-growth-tapers-down-in-fy26-12583833", "2026-09-28"),
    # Commerce
    "swish_fy26": _e("Swish spends Rs 145 Cr to generate Rs 48 Cr revenue in FY26", "fintrackr/swish-spends-rs-145-cr-to-generate-rs-48-cr-revenue-in-fy26-12837362", "2026-11-24"),
    "swish_round": _e("10-minute food delivery startup Swish raises $24 Mn led by Bertelsmann India Investments", "news/10-minute-food-delivery-startup-swish-raises-24-mn-led-by-bertelsmann-india-investments-12513814", "2026-09-10"),
    "fc_fy26": _e("FirstClub reports Rs 64 Cr revenue and Rs 97 Cr loss in FY26", "fintrackr/firstclub-reports-rs-64-cr-revenue-and-rs-97-cr-loss-in-fy26-12819732", "2026-11-18"),
    "fc_b": _e("Former Flipkart executive’s startup FirstClub raises $55 Mn led by Peak XV and Sofina", "news/former-flipkart-executives-startup-firstclub-raises-55-mn-led-by-peak-xv-and-sofina-11999444", "2026-06-04"),
    "fc_cap": _e("Decoding funding, valuation and cap table of quick commerce’s newest entrant FirstClub", "decoding/decoding-funding-valuation-and-cap-table-of-quick-commerces-newest-entrant-firstclub-12039944", "2026-06-15"),
    "fc_inc42": ("Can FirstClub Beat The Quick Commerce Money Trap?", "Inc42", _I + "features/can-firstclub-beat-the-quick-commerce-money-trap/", "2026-12-13", "full_article"),
    "knot_round": _e("Quick fashion delivery startup KNOT raises $5 Mn to scale 60 min delivery", "snippets/quick-fashion-delivery-startup-knot-raises-5-mn-to-scale-60-min-delivery-10897062", "2025-12-10"),
    "zilo": _e("Fashion quick commerce startup ZILO raises $15.3 Mn in Series A round", "news/fashion-quick-commerce-startup-zilo-raises-153-mn-in-series-a-round-11077867", "2026-02-05"),
    "klydo": _e("Former Udaan executives' quick fashion delivery startup Klydo halts operations", "news/former-udaan-executives-quick-fashion-delivery-startup-klydo-halts-operations-12136779", "2026-07-05"),
    # Consumer internet and fintech
    "snab_fy26": _e("Snabbit reports Rs 12 Cr revenue and Rs 168 Cr loss in FY26; claims 75X growth in core biz", "fintrackr/snabbit-reports-rs-12-cr-revenue-and-rs-168-cr-loss-in-fy26-claims-75x-growth-in-core-biz-12681745", "2026-10-16"),
    "snab_q2": _e("Snabbit matches Urban Company’s InstaHelp in NTV; burns Rs 32 Cr less in Q2 FY27", "news/snabbit-matches-urban-companys-instahelp-in-ntv-burns-rs-32-cr-less-in-q2-fy27-12682647", "2026-10-16"),
    "snab_d": _e("Snabbit raises $56 Mn in Series D round", "news/snabbit-raises-56-mn-in-series-d-round-11773254", "2026-04-28"),
    "snab_b": _e("Decoding Snabbit’s Series B round, valuation and captable", "fintrackr/decoding-snabbits-series-b-round-valuation-and-captable-9331453", "2025-06-03"),
    "insta_q1": _e("InstaHelp earns Rs 29 per order while losing Rs 346 in Q1 FY27", "news/instahelp-earns-rs-29-per-order-while-losing-rs-346-in-q1-fy27-12216148", "2026-07-31"),
    "uc_raise": _e("Urban Company approves Rs 2,500 Cr fundraise amid rising competition in InstaHelp", "news/urban-company-approves-rs-2500-cr-fundraise-amid-rising-competition-in-instahelp-12682445", "2026-10-16"),
    "kuku_fy26": _e("Kuku clocks Rs 1,484 Cr revenue and Rs 89 Cr PBT in FY26; spends Rs 1,100 Cr on marketing", "fintrackr/kuku-clocks-rs-1484-cr-revenue-and-rs-89-cr-pbt-in-fy26-splurges-rs-1100-cr-on-marketing-12613298", "2026-10-01"),
    "kuku_ai": _e("Kuku to build 1,000-member AI team ahead of Rs 3,500 Cr IPO", "news/kuku-to-build-1000-member-ai-team-ahead-of-rs-3500-cr-ipo-12507869", "2026-09-08"),
    "micro_300": _e("Microdramas clock $300 Mn revenue in a year; RMG users shift to offshore betting apps", "news/microdramas-clocks-300-mn-revenue-in-a-year-rmg-users-shift-to-offshore-betting-apps-11255370", "2026-03-23"),
    "micro_ret": _e("Microdrama has a retention problem. Everything else flows from it", "guest-post/microdrama-has-a-retention-problem-everything-else-flows-from-it-12121705", "2026-07-01"),
    "pocket_tv": _e("Pocket FM shuts microdrama vertical Pocket TV", "news/pocket-fm-shuts-microdrama-vertical-pocket-tv-12103388", "2026-06-25"),
    "stable_c": _e("Exclusive: Stable Money kicks off Series C with $14.3 Mn from existing investors", "exclusive/exclusive-stable-money-kicks-off-series-c-with-143-mn-from-existing-investors-12226556", "2026-08-04"),
    "stable_amfi": _e("Stable Money’s mutual fund distribution biz suspended by AMFI for 6 months", "news/stable-moneys-mutual-fund-distribution-biz-suspended-by-amfi-for-6-months-12003427", "2026-06-05"),
    "stable_pre": _e("Stable Money raises $25 Mn led by Peak XV at $175 Mn valuation", "news/stable-money-raises-25-mn-led-by-peak-xv-at-175-mn-valuation-11124268", "2026-02-18"),
    "stable_fy25": _e("Stable Money reports Rs 4.3 Cr revenue and Rs 45 Cr loss in FY25", "fintrackr/stable-money-reports-rs-43-cr-revenue-and-rs-45-cr-loss-in-fy25-11156962", "2026-02-26"),
    "zerodha_fd": _e("Zerodha rolls out fixed deposits on Coin app", "news/zerodha-rolls-out-fixed-deposits-on-coin-app-11705165", "2026-04-09"),
}

# Inc42 company directory pages: used only to confirm website addresses and registration years.
DIRECTORY = {
    "the-whole-truth": "the-whole-truth", "superyou": "superyou", "phab": "phab", "gladful": "gladful",
    "protein-pantry": "protein-pantry", "farmley": "farmley", "foxtale": "foxtale", "innovist": "innovist",
    "snitch": "snitch", "newme": "newme", "giva": "giva", "traya": "traya-health", "nua": "nua",
    "ultrahuman": "ultrahuman", "swish": "swish", "firstclub": "firstclub", "knot": "knot", "snabbit": "snabbit",
    "stable-money": "stable-money", "kuku": "kuku-fm",
}
