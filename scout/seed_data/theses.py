"""Three developed example theses, each with a sceptical challenge.

Section format: key: (narrative, [(evidence type, claim, refs)])
Challenge format: (area, severity, challenge, evidence type, refs, resolving test)
"""
V, S, I, A, U = "verified_fact", "source_supported", "interpretation", "assumption", "unknown"  # noqa: E741
HIGH, VALIDATE, MONITOR = ("High Priority for Further Evaluation", "Interesting, Requires Validation", "Monitor")

THESES = {
"protein-pantry": dict(
  conclusion=HIGH,
  rationale="The evidence justifies time, not capital. The company sits where the most useful evidence points: protein earns repeat purchase when it becomes an affordable meal. It is also early enough for the first institutional rounds. Repeat rate and margin after cold chain are unknown, and either could end the case.",
  sections={
  "executive_summary": ("Protein Pantry sells high-protein frozen soya chaap, kebabs, cutlets and falafels to urban Indian households. The case is that everyday protein will be won at the main meal, in familiar vegetarian formats, by a brand that controls its own production. The company is about a year old, so nearly all performance data comes from the company itself.", [
    (S, "It has raised Rs 9 crore in seed funding, mostly for its own factory.", ["PP1"]),
    (S, "It reports 30,000 households served across four cities.", ["PP2", "PP4"]),
    (U, "Repeat rate, gross margin and revenue are not public.", ["PP8"])]),
  "company_overview": ("Founded by Disha Bhattacharya and Prashanth Bhushan and based in Delhi. It makes its base, marinades and sauces in-house and sells through its own site and quick commerce.", [
    (S, "Available on Blinkit, FirstClub and Flipkart Minutes, with six more cities planned by the end of 2026.", ["PP4"]),
    (S, "Sources disagree on the founding date: November 2025 or 2024.", ["PP7"])]),
  "consumer_problem": ("Vegetarian households want more protein without changing what they cook or paying supplement prices. Bars and shakes solve this for a snack or a workout, but not for dinner.", [
    (S, "In a 2026 survey, 86% of snack buyers said protein influences choice, but only about 32% would pay more for it.", ["FA3"]),
    (V, "Average urban protein intake is already 63.4 g a day and rising, so the need is better quality and convenience more than a basic shortage.", ["T03"])]),
  "value_proposition": ("A dish people already order at restaurants, made cleaner and higher in protein, and ready in minutes.", [
    (S, "Products target one gram of protein for every ten calories, with no refined flour, preservatives or palm oil.", ["PP3"]),
    (I, "At about Rs 39 per 10 g of protein it is cheaper than a protein wafer, but dearer than pulse-based mixes.", ["PP6"])]),
  "why_now": ("Three changes meet here: protein interest has spread beyond fitness, quick commerce now carries frozen goods into homes, and whey inflation is hurting supplement-style products.", [
    (S, "Whey prices rose roughly fourfold between 2023 and 2026 according to a founder in the category.", ["GL3"]),
    (S, "Gladful's repeat rate reportedly doubled when it moved from a protein cookie to everyday meal mixes.", ["GL1", "GL2"])]),
  "market_opportunity": ("No reliable market size was found, and published protein market estimates are not comparable. The right estimate is bottom-up: households, meals per month and price per meal.", [
    (I, "Illustration: 10 lakh households buying two Rs 150 packs a month would be Rs 360 crore a year. This is arithmetic, not a forecast.", []),
    (U, "The number of households with regular freezer purchases in the target cities needs primary research.", [])]),
  "business_model": ("Branded packaged food with owned production. Owning the base should protect recipe and margin at scale, but it brings forward capital spending and makes low utilisation expensive.", [
    (S, "Seed capital is going mainly into the manufacturing unit.", ["PP1"]),
    (I, "Frozen distribution adds cost and wastage risk that ambient snacks do not carry.", [])]),
  "consumer_economics": ("No company data is available. The saved scenario uses illustrative assumptions to show what must be true, and it is deliberately not flattering.", [
    (A, "With a Rs 450 basket, 45% gross margin, Rs 110 variable cost and five orders a year, contribution lifetime value is about Rs 460 per customer.", []),
    (I, "At a Rs 350 acquisition cost that gives an LTV:CAC of about 1.3. Order frequency is the lever that matters most.", [])]),
  "growth_potential": ("Growth can come from new cities, more formats in the freezer, then food service. Moving beyond chaap is the real test of whether this is a brand or a product.", [
    (S, "The company plans to add formats and reach major cities within 12 to 24 months.", ["PP4"]),
    (I, "The plan depends on dark stores having freezer space, which platforms control.", [])]),
  "competitive_landscape": ("Direct competitors are unbranded chaap, regional frozen brands and large food companies. Indirect competitors are paneer, eggs and protein snacks.", [
    (S, "ITC agreed to buy Prasuma, which gives a large incumbent a frozen platform.", ["PP9"]),
    (S, "Protein snack brands such as SuperYou and Phab are well funded and compete for the same protein budget.", ["SU1", "PH1"])]),
  "competitive_advantage": ("Today the advantage is focus, recipe and early shelf presence. None of these is permanent. A lasting advantage would come from production cost, texture that rivals cannot match, and habitual repurchase.", [
    (S, "Chaap base, sauces and marinades are made in-house.", ["PP3"]),
    (I, "If texture and protein density are truly hard to match, blind tasting against rivals will show it.", [])]),
  "founder_assessment": ("Not assessed. Public information gives the founders' names and little about their operating history. No conclusion is drawn here.", [
    (U, "Food manufacturing experience, division of roles and prior working relationship need to be established in person.", [])]),
  "key_risks": ("The main risks are commercial and operational, not demand awareness.", [
    (I, "Cold-chain cost could absorb the product margin at small basket sizes.", []),
    (I, "Dependence on one format and a few quick-commerce platforms.", ["PP4"]),
    (I, "Concerns about soya and processed food could limit frequency, especially for children.", []),
    (S, "Regulators have questioned protein claims made by other brands.", ["T04"])]),
  "bear_case": ("Trial is driven by novelty and platform visibility. Customers buy twice, then return to paneer. The factory runs below capacity, freight and wastage take the margin, and a large frozen company launches a cheaper high-protein range on the same shelf.", [
    (S, "Gladful's first product shows the pattern: early interest, then repeat of only 15 to 20%.", ["GL1"]),
    (I, "The company would then need further capital to fund capacity it cannot fill.", [])]),
  "diligence_questions": ("These should be answered with data before any term sheet discussion.", [
    (U, "What share of customers from each month reorder within 30, 60 and 90 days, without a discount?", []),
    (U, "What is contribution per order by channel after freight, commission, wastage and platform advertising?", []),
    (U, "At what factory utilisation does gross margin reach the plan?", []),
    (U, "What share of revenue comes from the top two products?", []),
    (U, "How does an independent laboratory's protein result compare with the label?", [])]),
  "recommendation": ("Prioritise a founder meeting and a data request. This is a recommendation to do the work, not to invest.", [
    (I, "Move forward if 60-day repeat at full price is above 30% and contribution after cold chain is positive on quick commerce.", []),
    (I, "Stop if repeat depends on discounts or the hero product stays above 70% of sales after two new launches.", [])]),
  },
  verdict="This may be a good product looking for a venture-scale business. Every sign of demand comes from a press release, and the company is putting scarce seed money into a factory before showing repeat purchase. I would take the meeting, but I would not call this conviction.",
  suggested=VALIDATE,
  kill=["60-day repeat below 25% at full price", "Negative contribution per quick-commerce order after wastage", "Protein content fails an independent test", "Hero product still above 70% of revenue after two launches"],
  challenges=[
    ("Missing evidence", "High", "The case leans on 30,000 households and a “strong repeat rate”. Neither comes with a definition. A household may have received a sample or bought once at a deep discount.", S, ["PP2", "PP8"], "Monthly cohort table with orders, discounts and channel"),
    ("Weak assumption", "High", "Gladful's repeat improved in low-priced ambient breakfast mixes for children. The thesis carries that lesson over to frozen adult meals without proof.", I, ["GL2"], "Compare 60-day repeat with ambient mixes on the same platform"),
    ("Margin pressure", "High", "A Rs 150 frozen pack must pay for cold storage, insulated delivery, platform commission and wastage. The basket may simply be too small.", I, ["PP5"], "Contribution per order by channel for the last three months"),
    ("Overestimated market", "Medium", "Urban protein intake is already rising and only about a third of surveyed consumers would pay more. Interest in protein is not the same as spending on it.", S, ["T03", "FA3"], "Bottom-up count of households with regular frozen purchases"),
    ("Customer acquisition", "Medium", "Frozen products are hard to sample. If quick-commerce advertising becomes the main route to trial, cost will rise as funded snack brands bid for the word “protein”.", I, ["SU1", "PH1"], "Share of new customers from paid placement, by month"),
    ("Retention", "High", "Chaap is a treat for many households, not a weekly staple. One or two orders a quarter would break the model.", I, [], "Median days between orders for customers with at least three orders"),
    ("Competitive threat", "Medium", "A company like ITC can add a high-protein range to an existing cold chain and price below cost for a year.", S, ["PP9"], "Blind taste test and price comparison against two frozen brands"),
    ("Operational complexity", "Medium", "Building a factory, adding six cities and launching new formats together is a lot for a one-year-old team.", S, ["PP1", "PP4"], "Hiring plan and factory schedule with named owners"),
    ("Regulation", "Medium", "Protein and “clean” claims are drawing attention. A failed lab test would damage a brand built on trust.", S, ["T04"], "Independent tests on three random retail batches"),
    ("Reason it may fail", "High", "The most likely failure is quiet: decent launch, average repeat, rising fixed cost, and a next round that depends on a story instead of cohorts.", I, [], "Six consecutive monthly cohorts before the next round")]),

"firstclub": dict(
  conclusion=VALIDATE,
  rationale="The consumer promise is clear and early engagement looks strong. The cost of delivering it is very high, the incumbents are responding and valuation is rising ahead of proof. One mature store with positive contribution would change the view.",
  sections={
  "executive_summary": ("FirstClub is a premium quick grocery service in Bengaluru that competes on quality and curation. High order value and frequency suggest real demand. First-year accounts show a loss larger than revenue and meaningful write-offs, so the open question is store economics.", [
    (V, "First-year revenue was Rs 64 crore with a net loss of Rs 97.5 crore.", ["FC1", "FC2"]),
    (S, "Customers reportedly place more than four orders a month.", ["FC4"]),
    (U, "Mature-store contribution is not public.", ["FC10"])]),
  "company_overview": ("Founded in 2024 by former Flipkart executive Ayyappan Rajagopal with Arvind Charanyan, and launched in June 2025. It runs its own dark stores and has recently added beauty and personal care.", [
    (S, "It has raised $86 million, including $55 million in June 2026.", ["FC7"]),
    (S, "It is reported to be discussing a further $100 million.", ["FC8"])]),
  "consumer_problem": ("Affluent shoppers worry about adulteration, additives and inconsistent freshness, and do not want to check every label.", [
    (S, "In a 2026 survey, 62% of respondents ranked ingredient transparency as the most important factor in choosing a snack brand.", ["FC7"]),
    (I, "Trust is valuable mainly in fresh food, dairy and children's food, where the risk feels personal.", [])]),
  "value_proposition": ("A smaller shop where everything has been checked.", [
    (S, "More than 200 ingredients are barred, and staples such as milk, flour and paneer are lab-tested.", ["FC7"])]),
  "why_now": ("Speed has stopped being a reason to choose an app, which opens space for a different promise. The same opening is visible to larger platforms.", [
    (S, "Blinkit, Zepto, Instamart and Flipkart Minutes are all developing premium selections.", ["FC6"])]),
  "market_opportunity": ("The target is a limited number of high-spending households in a few cities. Depth of spend matters more than reach.", [
    (S, "About 1.7 lakh households were served in the first year.", ["FC4"]),
    (U, "The number of households able to support this basket outside Bengaluru is unknown.", [])]),
  "business_model": ("Own-inventory grocery with additional service income. It keeps control of quality, and carries stock, wastage and store cost.", [
    (V, "About 87% of FY26 operating revenue came from selling goods; the rest from services.", ["FC1"]),
    (V, "Write-offs were Rs 10 crore, about 18% of goods revenue.", ["FC3"])]),
  "consumer_economics": ("Order value and frequency are the attractive part. Cost per order is the unattractive part. The saved scenario uses illustrative inputs.", [
    (S, "Average order value was about Rs 1,200 at the Series A, nearly double leading rivals according to the founder.", ["FC5"]),
    (I, "FY26 spending works out to more than Rs 1,690 per order.", ["FC9"]),
    (I, "Rs 1,200 across one million orders would be Rs 120 crore, well above the FY26 revenue figure. Timing, order value and revenue recognition may explain the gap. It needs reconciling.", ["FC1", "FC5"])]),
  "growth_potential": ("Growth can come from more spend per household, own brands and new cities. Beauty adds margin but moves away from the core promise.", [
    (S, "Beauty and personal care launched in November 2026 with more than 80 brands.", ["FC6"])]),
  "competitive_landscape": ("Large quick-commerce platforms, premium supermarkets and specialist fresh brands all serve parts of this customer.", [
    (S, "Rivals can add premium shelves to stores that already have order density.", ["FC6"])]),
  "competitive_advantage": ("The advantage is a rule-based quality standard that customers can understand. It becomes durable only if members change behaviour because of it.", [
    (I, "Own-label staples with published test results would be harder to copy than a curated list of brands.", [])]),
  "founder_assessment": ("The founder has senior e-commerce experience, which is relevant. No reference calls have been made.", [
    (S, "Ayyappan Rajagopal is a former Flipkart executive.", ["FC7"]),
    (U, "Grocery operating depth in the wider team needs checking.", [])]),
  "key_risks": ("Store economics, competition and expansion before proof.", [
    (V, "The company spent Rs 2.65 for every rupee of operating revenue in FY26.", ["FC2"]),
    (I, "Quality checks add handling and wastage that rivals do not carry.", ["FC3"]),
    (S, "Results are concentrated in one city.", ["FC4"])]),
  "bear_case": ("The best customers use FirstClub for a few trusted items and buy everything else from a faster app. Stores never reach the order density they need, and rivals copy the premium shelf.", [
    (S, "An analyst quoted by Inc42 says mature dark stores need 1,500 to more than 2,100 daily orders to cover fixed costs, though the threshold could differ here.", ["FC4"])]),
  "diligence_questions": ("The answers should be at store level.", [
    (U, "What are orders per day, order value and contribution for the oldest five stores?", []),
    (U, "What share of a member's total grocery spend does FirstClub hold?", []),
    (U, "How has the write-off rate moved each month?", []),
    (U, "How do revenue, gross merchandise value and order value reconcile?", []),
    (U, "What is six-month retention for customers acquired without an offer?", [])]),
  "recommendation": ("Worth serious validation, with price discipline. The next step is evidence from mature stores, not another city.", [
    (I, "Upgrade if the oldest stores are positive after wastage and delivery, and retention holds without offers.", []),
    (I, "Downgrade if expansion begins before that is shown.", [])]),
  },
  verdict="Affluent customers like good groceries delivered quickly. That was never in doubt. The accounts show a business that spends far more than it earns while four larger companies build the same shelf on stores they already own. Valuation is moving faster than proof.",
  suggested=MONITOR,
  kill=["No mature store with positive contribution within twelve months", "Write-offs still above 8% of goods revenue", "Falling share of spend among oldest members", "Second city opened on lower order value and frequency"],
  challenges=[
    ("Weak assumption", "High", "The thesis treats a high order value as proof of loyalty. It could simply be a stock-up basket spread across several apps.", I, ["FC5"], "Member survey plus share-of-wallet data"),
    ("Missing evidence", "High", "There is no store-level data at all. A company-wide loss can hide good old stores, or bad ones.", U, ["FC10"], "Profit and loss for the oldest five stores"),
    ("Margin pressure", "High", "Quality rules create waste. Write-offs at about 18% of goods revenue would consume most of a grocer's gross margin.", V, ["FC3"], "Monthly write-off rate by category"),
    ("Competitive threat", "High", "Rivals do not need to match every rule. A good-enough premium shelf with better density will take the marginal order.", S, ["FC6"], "Order trend in areas where rivals launched premium ranges"),
    ("Overestimated market", "Medium", "The target household is rare outside a few neighbourhoods in three or four cities.", I, [], "Pin-code count of target households with observed spend"),
    ("Customer acquisition", "Medium", "Advertising was Rs 13.4 crore for the first 1.7 lakh households. Later households are likely to care less about quality and cost more.", I, ["FC4"], "Acquisition cost by monthly cohort"),
    ("Retention", "Medium", "Four orders a month is an average. A small core may hide a long tail that has already left.", S, ["FC4"], "Distribution of orders per member and month-6 retention"),
    ("Operational complexity", "Medium", "Testing, sorting and curating by hand is manageable in one city and difficult in five.", I, ["FC7"], "Quality cost per order as volume doubles"),
    ("Regulation", "Low", "Public claims about barred ingredients invite challenge from brands and regulators if applied inconsistently.", I, ["FC7"], "Review of testing records and claim approvals"),
    ("Reason it may fail", "High", "It raises at a high price on engagement, expands to justify that price, and meets the next round with store economics unproven.", I, ["FC8"], "Board plan that ties city launches to store milestones")]),

"traya": dict(
  conclusion=MONITOR,
  rationale="A strong company with real growth and a thoughtful model. It is no longer an early-stage opportunity, most of its latest round went to existing shareholders, and advertising is growing faster than revenue. It is most useful as a template for guided care in other conditions.",
  sections={
  "executive_summary": ("Traya sells personalised hair-loss treatment that combines diagnosis, products and coaching. Revenue is close to Rs 600 crore and growing quickly. Growth relies on heavy advertising, and the evidence on outcomes and refunds is mixed.", [
    (V, "Revenue grew 73% to Rs 585 crore in FY26.", ["TR1"]),
    (V, "Advertising was about 47% of revenue.", ["TR2"]),
    (S, "The December 2026 round was 70% secondary.", ["TR5"])]),
  "company_overview": ("Founded in 2019 by Saloni Anand and Altaf Saiyed and based in Mumbai. It sells customised kits after a hair test and has 42 offline centres.", [
    (S, "The company says it has served more than 20 lakh people.", ["TR6"])]),
  "consumer_problem": ("Hair loss is common, emotional and confusing. Customers try several products, stop early and do not know what caused the problem.", [
    (I, "The purchase is driven by hope and worry, which raises willingness to pay and also the risk of disappointment.", [])]),
  "value_proposition": ("A plan, a doctor and a coach, instead of one more bottle.", [
    (S, "It combines dermatology, nutrition and Ayurveda with app reminders and coaching.", ["TR6"]),
    (S, "The company cites a published study with favourable results against minoxidil alone.", ["TR7"])]),
  "why_now": ("Consumers now accept online consultation for sensitive needs, and brands can support months of treatment through an app.", [
    (S, "Other guided or nutrition-led health brands are scaling and being acquired.", ["T08"])]),
  "market_opportunity": ("Hair loss affects many adults, but the number willing to pay for months of treatment is unknown. No market size is quoted because none was verified.", [
    (U, "The share of qualified leads who start and finish treatment is needed to size the opportunity.", ["TR10"])]),
  "business_model": ("High-margin product kits with a service layer and heavy direct marketing.", [
    (V, "Materials were about 24% of revenue in FY26.", ["TR3"]),
    (I, "The service layer should be judged by completion and refunds, not by its cost alone.", [])]),
  "consumer_economics": ("Value per customer is limited by the length of treatment unless customers move to maintenance or other conditions. The saved scenario uses illustrative inputs.", [
    (I, "FY26 advertising of Rs 275 crore exceeds all other single costs, so acquisition efficiency decides profit.", ["TR2"]),
    (U, "Customer acquisition cost and revenue after month six are not public.", ["TR10"])]),
  "growth_potential": ("Growth options are offline centres, gut health, skin and international markets.", [
    (S, "New capital is intended for centres, research and entry into new markets.", ["TR6"]),
    (I, "Trust in hair does not automatically transfer to gut health.", [])]),
  "competitive_landscape": ("Traya competes with generic medicines, dermatologists, transplant clinics and other digital health brands.", [
    (I, "Generic minoxidil sets a low price reference for any customer who researches the category.", [])]),
  "competitive_advantage": ("Clinical process, treatment data and brand awareness. The strength of the data advantage depends on whether it improves results.", [
    (S, "The company reports using AI-backed tools for adherence.", ["TR6"]),
    (U, "No evidence was found that outcomes improve as the dataset grows.", [])]),
  "founder_assessment": ("The founders have built a large business in a difficult category. No references have been taken.", [
    (U, "Founder selling in the latest round, and their plans after it, should be understood.", ["TR5"])]),
  "key_risks": ("Marketing dependence, outcomes, claims and price.", [
    (V, "Advertising grew faster than revenue in FY26 and the loss widened.", ["TR2", "TR4"]),
    (S, "Public complaints mention lack of results and disputed refunds.", ["TR8"]),
    (I, "Health claims for Ayurveda and prescription products face different rules, which adds compliance work.", [])]),
  "bear_case": ("The easiest customers have already been reached. Each new customer costs more, completes less and complains more, while expansion into new conditions repeats the same marketing expense.", [
    (V, "Net loss widened to Rs 29 crore even as revenue grew 73%.", ["TR1", "TR4"]),
    (S, "OZiva shows a similar pattern in a neighbouring category, with marketing at about 53% of revenue.", ["T07"])]),
  "diligence_questions": ("Focus on outcomes and life after treatment.", [
    (U, "What share of customers complete month three and month five, by cohort?", []),
    (U, "What is the refund rate, including rejected requests?", []),
    (U, "How has acquisition cost changed over the last eight quarters?", []),
    (U, "What share of revenue comes from customers after their first treatment ends?", []),
    (U, "Which marketing claims have had independent legal and clinical review?", [])]),
  "recommendation": ("Monitor the company and study the model. Look for earlier teams applying guided care to conditions with longer or lifelong need.", [
    (I, "Revisit if advertising falls below 35% of revenue while growth stays above 40%.", []),
    (I, "The better early-stage idea may be guided care for hormonal or metabolic conditions.", [])]),
  },
  verdict="Traya has built an effective machine for finding worried customers. The unanswered question is whether it is equally effective at treating them. With nearly half of revenue going to advertising and most of the new round going to sellers, I need outcome data before I accept the health-platform story.",
  suggested=MONITOR,
  kill=["Month-five completion below 30%", "Refund and dispute rate rising by cohort", "Acquisition cost rising for four quarters in a row", "Regulatory action on treatment claims"],
  challenges=[
    ("Customer acquisition", "High", "Advertising nearly doubled while revenue grew 73%. Growth is getting more expensive.", V, ["TR1", "TR2"], "Acquisition cost by quarter and channel"),
    ("Retention", "High", "A successful treatment ends. An unsuccessful one ends sooner. Either way, repeat revenue is not guaranteed.", I, ["TR10"], "Revenue per customer from month 7 to month 24"),
    ("Weak assumption", "High", "The thesis assumes the service layer improves outcomes. No independent evidence reviewed here shows that.", U, ["TR7"], "Independent review of the cited study and raw completion data"),
    ("Missing evidence", "High", "Completion and refund rates are absent. For a treatment company these are the product.", U, ["TR10"], "Cohort data for completion, refunds and disputes"),
    ("Regulation", "Medium", "Claims that combine medicine and Ayurveda, and guarantees of results, attract scrutiny.", I, ["TR8"], "Legal review of the twenty most-used advertisements"),
    ("Overestimated market", "Medium", "Twenty lakh customers already served could be a large share of people willing to pay for this treatment.", I, ["TR6"], "New-customer growth split from price and mix"),
    ("Competitive threat", "Medium", "Generic treatment is cheap and doctors are becoming easier to reach online.", I, [], "Win and loss reasons from lapsed customers"),
    ("Margin pressure", "Medium", "Offline centres add rent and staff to a model whose appeal is high product margin.", I, ["TR3"], "Payback for the oldest ten centres"),
    ("Operational complexity", "Low", "Gut, skin and overseas launches need different clinicians, products and approvals.", S, ["TR6"], "Milestones and budget by new condition"),
    ("Reason it may fail", "Medium", "The company does not need to collapse to be a poor investment. Growth slows, marketing stays high and the entry price assumed a platform.", I, ["TR5"], "Return scenarios without any new condition")]),
}

BUSINESS = {
"protein-pantry": {
    "revenue_streams": (S, "Sale of packaged frozen food through its own site and quick commerce.", ["PP4"]),
    "pricing_strategy": (I, "About Rs 150 for 38 g of protein puts it between pulse mixes and protein snacks. It needs to stay near restaurant or paneer prices per meal.", ["PP5", "PP6"]),
    "acquisition_channels": (I, "Quick-commerce search and placement are likely the main route to trial. Channel split is not public.", ["PP8"]),
    "repeat_potential": (S, "The company claims strong repeat without giving a figure. A main-meal format can support two or more orders a month if families adopt it.", ["PP2"]),
    "distribution_economics": (I, "Freezer space, cold transport and platform commission take a larger share of a small basket than in ambient food.", []),
    "gross_margin_drivers": (I, "Soya input cost, yield, labour and factory utilisation. In-house production helps only when the plant is busy.", ["PP1", "PP3"]),
    "contribution_margin": (U, "Unknown. Ask for contribution per order after freight, commission, wastage and promotions.", ["PP8"]),
    "inventory": (I, "Frozen shelf life is a benefit; storage cost and platform returns are the trade-off.", []),
    "working_capital": (I, "Moderate: raw material, packaging, finished stock and platform payment terms.", []),
    "operational_complexity": (S, "High for its size: own factory, cold chain and six planned city launches.", ["PP1", "PP4"]),
    "technology": (I, "Food science and process, not software. The question is whether texture and protein density are hard to copy.", ["PP3"])},
"the-whole-truth": {
    "revenue_streams": (V, "Product sales were the only operating revenue in FY25, at Rs 216 crore.", ["TW1"]),
    "pricing_strategy": (I, "Premium pricing supported by ingredient disclosure.", []),
    "acquisition_channels": (V, "Advertising was about 19% of FY25 revenue, low beside personal care brands and supported by content and brand trust.", ["TW3"]),
    "repeat_potential": (I, "Powders and nut butters suit regular use; bars and chocolate are more occasional. Mix is not public.", ["TW5"]),
    "distribution_economics": (V, "Marketplace charges and transport were about Rs 9 crore each in FY25.", ["TW3"]),
    "gross_margin_drivers": (V, "Materials were about 61% of revenue in FY25. Whey, nuts and cocoa are exposed to price swings.", ["TW3"]),
    "contribution_margin": (U, "Not reported by product. Whey-heavy lines probably carry the most risk.", ["TW5"]),
    "inventory": (I, "Ambient products with good shelf life; imported inputs may need longer cover.", []),
    "working_capital": (S, "Part of the Series D is intended for working capital and more in-house manufacturing.", ["TW4"]),
    "operational_complexity": (I, "Medium to high: several categories, own manufacturing and preparation for public markets.", ["TW4"]),
    "technology": (I, "Brand and formulation led. Little evidence of a technology advantage.", [])},
"phab": {
    "revenue_streams": (S, "Sale of protein milkshakes, energy bars and snacks.", ["PH1"]),
    "pricing_strategy": (U, "Current prices were not reviewed. Compare price per 10 g of protein with SuperYou and Yoga Bar.", ["PH4"]),
    "acquisition_channels": (S, "Shelf presence in modern and general trade, plus quick commerce.", ["PH2"]),
    "repeat_potential": (I, "Ready-to-drink formats can become habitual near gyms and offices, but switching is easy.", []),
    "distribution_economics": (I, "Offline reach brings distributor and retailer margin, returns and credit.", ["PH2"]),
    "gross_margin_drivers": (I, "Dairy or whey cost, packaging and contract manufacturing terms.", ["GL3"]),
    "contribution_margin": (U, "Unknown. Ask for contribution by channel after trade spending.", ["PH4"]),
    "inventory": (I, "Short-to-medium shelf life needs careful offline replenishment.", []),
    "working_capital": (I, "Likely higher than an online brand because retailers buy on credit.", []),
    "operational_complexity": (I, "Medium: many outlets and several product types.", ["PH2"]),
    "technology": (U, "No technology differentiation was found.", [])},
"firstclub": {
    "revenue_streams": (V, "About 87% from selling goods and the rest from delivery, warehousing, marketing and licence income in FY26.", ["FC1"]),
    "pricing_strategy": (I, "Premium range and basket, with trust used to justify price.", ["FC5"]),
    "acquisition_channels": (V, "Advertising was Rs 13.4 crore in FY26, about 21% of revenue.", ["FC1"]),
    "repeat_potential": (S, "More than four orders a month per customer is reported.", ["FC4"]),
    "distribution_economics": (I, "Own dark stores need daily order density. A premium segment provides fewer orders per area.", ["FC10"]),
    "gross_margin_drivers": (V, "Materials were Rs 53.9 crore against Rs 55.5 crore of goods sales, which leaves very little product margin in the first year.", ["FC1"]),
    "contribution_margin": (U, "Not public. FY26 spending per order was above Rs 1,690.", ["FC9", "FC10"]),
    "inventory": (V, "Rs 10 crore written off in FY26.", ["FC3"]),
    "working_capital": (I, "Fast-moving stock helps; fresh food and wider beauty range work against each other.", []),
    "operational_complexity": (I, "Very high: testing, fresh sourcing, stores and last-mile delivery.", ["FC7"]),
    "technology": (I, "Demand forecasting and quality tracking matter, but no clear edge is visible.", [])},
"traya": {
    "revenue_streams": (V, "Customised hair-care kits were the only operating revenue in FY26.", ["TR1"]),
    "pricing_strategy": (I, "Monthly kits over a multi-month plan. Price is judged against hope of regrowth, not product cost.", []),
    "acquisition_channels": (V, "Advertising was Rs 275 crore in FY26, about 47% of revenue.", ["TR2"]),
    "repeat_potential": (U, "High during treatment; unknown after it ends.", ["TR10"]),
    "distribution_economics": (S, "Direct online sales plus 42 centres.", ["TR6"]),
    "gross_margin_drivers": (V, "Materials were about 24% of revenue in FY26.", ["TR3"]),
    "contribution_margin": (I, "Depends on coach and doctor time, refunds and advertising per started treatment.", ["TR10"]),
    "inventory": (I, "Low to moderate; kits share common components.", []),
    "working_capital": (I, "Favourable if customers pay in advance for a month or more.", []),
    "operational_complexity": (S, "Medium to high: clinicians, coaching, products, centres and new conditions.", ["TR6"]),
    "technology": (S, "Hair test, adherence reminders and AI-backed tools.", ["TR6"])},
}

# Illustrative unit economics: (name, inputs, note)
SCENARIOS = {
"protein-pantry": ("Illustrative base case", dict(aov=450, gross_margin_pct=45, variable_cost_per_order=110, cac=350, period_months=12, orders_mode="direct", orders_per_customer=5), "Every input is an illustrative assumption: three packs per order near listed prices, a frozen-food margin and cold-chain delivery. None is company data."),
"the-whole-truth": ("Illustrative base case", dict(aov=900, gross_margin_pct=45, variable_cost_per_order=150, cac=450, period_months=12, orders_mode="direct", orders_per_customer=4), "Illustrative assumptions. FY25 materials were about 61% of revenue, so a 45% gross margin assumes improvement. None is company data."),
"phab": ("Illustrative base case", dict(aov=500, gross_margin_pct=48, variable_cost_per_order=110, cac=300, period_months=12, orders_mode="direct", orders_per_customer=4), "Every input is an illustrative assumption. No Phab financials were found."),
"firstclub": ("Illustrative base case", dict(aov=1100, gross_margin_pct=24, variable_cost_per_order=190, cac=800, period_months=12, orders_mode="direct", orders_per_customer=30), "Illustrative assumptions. Order value is set near the founder's Series A statement; margin and costs are placeholders, not company data."),
"traya": ("Illustrative base case", dict(aov=2400, gross_margin_pct=76, variable_cost_per_order=420, cac=3200, period_months=12, orders_mode="direct", orders_per_customer=4), "Illustrative assumptions. Gross margin uses the FY26 materials ratio, which ignores some product costs. None is company data."),
}
