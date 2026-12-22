"""Preloaded run of the Thesis-to-Opportunity Engine for the guided demo."""
SIGNAL = "Urban Indian consumers are increasingly looking for convenient, affordable and high-quality protein options."

ENGINE = dict(
  title="Everyday protein for urban Indian households",
  consumer=dict(
    changing_behaviour="Protein is moving from a fitness purchase to a normal reason for choosing a snack, a breakfast or a dinner.",
    target_customer="Urban vegetarian and mixed-diet households in the top 10 to 15 cities. The first buyers are young professionals and mothers of school-age children.",
    problem="Getting enough good-quality protein at an ordinary meal, without cooking something new or paying supplement prices.",
    frequency="Daily need. Purchase could be weekly if the product replaces part of a meal, and monthly or less if it remains a treat.",
    adoption_drivers=["Familiar taste and format", "Price per serving close to paneer or eggs", "Ten-minute availability", "Short ingredient list", "Visible protein quantity"]),
  market=dict(
    structure="Fragmented. Supplements, protein snacks, dairy and unbranded staples all compete for the same need. Large food companies are buying their way in.",
    segments=["Fitness users who already buy whey", "Snackers looking for a better treat", "Mothers packing tiffin", "Vegetarian families cooking dinner"],
    alternatives=["Paneer, eggs, dal, curd and soya chunks", "Whey and protein bars", "High-protein dairy", "Restaurant and delivery meals"],
    pricing_dynamics="Products reviewed cost roughly Rs 23 to 57 per 10 g of protein. Pulse mixes sit at the low end and wafers at the high end. Whey inflation pushes supplement-style products further from mass prices.",
    distribution="Quick commerce is the natural launch channel. Freezer and chiller space is limited and controlled by platforms. General trade matters later for ambient snacks.",
    purchase_frequency="Assumption to test: two to four orders a month for meal formats, one to two for snacks.",
    potential_margins="Unknown by company. Filed accounts show materials at 61% of revenue for one clean-label brand and 71% for a nut-led snack brand, well above personal care.",
    adoption_barriers=["Taste and texture", "Concern about soya and processed food", "Price premium that only a third of surveyed buyers accept", "Cold-chain reach"]),
  business_models=[
    dict(model="Protein-first frozen and ready-to-cook meals", logic="Replaces part of dinner, so frequency can be high. Few national brands lead.", main_weakness="Cold-chain cost on a small basket."),
    dict(model="Breakfast and tiffin mixes", logic="Low price per serving, ambient storage and a clear daily occasion.", main_weakness="Easy to copy; needs strong parent trust."),
    dict(model="Protein snacks", logic="Wide distribution and impulse purchase.", main_weakness="Crowded, with heavy brand spending."),
    dict(model="High-protein dairy and beverages", logic="Habitual use and natural protein.", main_weakness="Large dairies have a cost and supply advantage."),
    dict(model="Subscription nutrition", logic="Predictable demand from committed users.", main_weakness="Small audience and high churn."),
    dict(model="Non-whey protein ingredients", logic="Benefits from whey inflation across many brands.", main_weakness="Longer sales cycle; a different type of company.")],
  companies=[
    dict(company_id="protein-pantry", fit="Direct", reason="Main-meal format with own production; the closest match to this observation.", refs=["PP3", "PP4", "PP6"]),
    dict(company_id="gladful", fit="Direct", reason="Learned that everyday meals earn more repeat than protein treats.", refs=["GL1", "GL2", "GL6"]),
    dict(company_id="the-whole-truth", fit="Direct", reason="Scaled reference for demand and for ingredient cost pressure.", refs=["TW1", "TW3"]),
    dict(company_id="superyou", fit="Adjacent", reason="Mass snack format; convenient, but the dearest protein per gram reviewed.", refs=["SU1", "SU3"]),
    dict(company_id="phab", fit="Adjacent", reason="Convenient drinks and bars with offline reach; affordability not established.", refs=["PH1", "PH2"]),
    dict(company_id="farmley", fit="Weak", reason="Healthy snacks with useful survey data, though protein is not the core product.", refs=["FA3"])],
  thesis=dict(
    core_thesis="The largest everyday-protein business in urban India is likely to look like a food brand, not a supplement brand. It will win a regular meal with a familiar product at a price close to paneer or eggs.",
    why_now="Awareness is broad, quick commerce can carry frozen and fresh formats, and whey inflation has weakened the economics of protein treats.",
    consumer_insight="People say they want protein but repeat only when it fits an existing meal and budget. Gladful's change of product is the clearest evidence available.",
    market_opportunity="Existing household spending on protein-rich foods and convenient meals. Size it bottom-up by households and occasions. No published figure is relied on here.",
    business_model="Branded meal components with controlled production, launched on quick commerce and later extended to general trade or food service.",
    competitive_advantage="Taste and texture at a high protein density, production cost and habit. Awareness alone can be bought by rivals.",
    scalability="Good if one plant supplies several cities and formats. Limited if each city needs its own cold chain at low volume.",
    key_risks=["Repeat falls after trial", "Cold-chain cost", "Large food companies enter", "Challenge to protein claims"],
    counterarguments=["Average urban protein intake is already rising without new brands", "Only about a third of surveyed buyers would pay more for protein", "Paneer, eggs and dal are hard to beat on price and trust"],
    invalidation=["60-day repeat at full price stays below 25% across three brands", "Contribution per order stays negative above a Rs 400 basket", "Large incumbents reach equal taste at a 20% lower price"]),
  evidence_used=[
    dict(text="Protein cookies earned 15 to 20% repeat; everyday mixes reached about 40%.", type="source_supported", refs=["GL1", "GL2"]),
    dict(text="86% of surveyed snack buyers consider protein, and about 32% would pay more.", type="source_supported", refs=["FA3"]),
    dict(text="Urban protein intake averaged 63.4 g a day in 2023-24.", type="verified_fact", refs=["T03"]),
    dict(text="Whey prices rose about fourfold in three years, according to a founder.", type="source_supported", refs=["GL3"]),
    dict(text="Yoga Bar more than doubled turnover in FY26 and is now fully owned by ITC.", type="source_supported", refs=["T01"])],
  founder_checklist=["Food manufacturing experience in the founding team", "Evidence of changing the product after customer feedback", "Command of cost per gram, yield and wastage", "Relationships with quick-commerce category teams", "Clear division between product, factory and brand roles", "Reference calls with suppliers and former colleagues"],
  founder_questions=["Which meal are you replacing, and what did customers buy before?", "Show repeat by monthly cohort with discounts removed. What changed between the best and worst month?", "What does one order contribute after freight, commission, wastage and advertising?", "Why build a factory now instead of using a contract manufacturer?", "What did you launch that failed, and how quickly did you stop it?", "If a large food company copied your best product tomorrow, what would customers miss?"],
  validation_plan=[
    dict(question="Do customers repeat at full price?", evidence_needed="Order-level cohorts by channel", how_to_get_it="Data request to founders", threshold="60-day repeat above 30%"),
    dict(question="Does the unit work?", evidence_needed="Contribution per order after all variable cost", how_to_get_it="Management accounts and platform statements", threshold="Positive on quick commerce at current basket"),
    dict(question="Is it a meal or a treat?", evidence_needed="Use occasion and what was replaced", how_to_get_it="25 customer calls and a two-week diary", threshold="At least half replace a main-meal item"),
    dict(question="Is the product better?", evidence_needed="Blind taste and label test", how_to_get_it="40-person test against three alternatives; independent laboratory", threshold="Preferred by 60%; protein within 10% of label"),
    dict(question="Can it travel?", evidence_needed="Launch curve in a second city", how_to_get_it="Weekly sales per store for the first 12 weeks", threshold="At least 70% of home-city rate by week 12")])
