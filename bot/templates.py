# pyrefly: ignore [missing-import]
import logging
from datetime import datetime
from typing import Any

logger = logging.getLogger("VeraTemplates")


def get_lang_pref(merchant: dict, customer: dict | None) -> bool:
    """
    Checks whether Hindi or Hindi-English code-mix is preferred.
    Prioritizes customer preference if customer context is provided.
    """
    if customer:
        pref = customer.get("identity", {}).get("language_pref", "en")
        return "hi" in pref.lower() or "mix" in pref.lower()

    langs = merchant.get("identity", {}).get("languages", [])
    return any("hi" in str(l).lower() for l in langs)


def get_owner_salutation(merchant: dict, category_slug: str) -> str:
    """
    Returns the appropriate salutation for the owner.
    For dentists, prefixes with 'Dr.' as per category rules.
    """
    owner_name = merchant.get("identity", {}).get("owner_first_name")
    if not owner_name:
        biz_name = merchant.get("identity", {}).get("name", "Partner")
        return f"Dr. {biz_name}" if category_slug == "dentists" else biz_name

    if category_slug == "dentists":
        return f"Dr. {owner_name}"
    return owner_name


def get_active_offer_title(merchant: dict) -> str:
    """
    Extracts the first active offer title from the merchant's catalog.
    Falls back to a safe general growth offer title.
    """
    offers = merchant.get("offers", [])
    for o in offers:
        if o.get("status") == "active" and o.get("title"):
            return o["title"]
    return ""


def get_clean_percentage(val: Any) -> str:
    """
    Formats decimal values to human-readable percentages defensively.
    """
    if val is None:
        return "0%"
    try:
        f_val = float(val)
        if abs(f_val) < 1.0:
            return f"{abs(int(f_val * 100))}%"
        return f"{abs(int(f_val))}%"
    except (ValueError, TypeError):
        return str(val)


# =============================================================================
# STRATEGY COMPOSTIONS
# =============================================================================


def compose_research_digest(category: dict, merchant: dict, trigger: dict) -> dict:
    slug = category.get("slug", "general")
    owner = get_owner_salutation(merchant, slug)
    payload = trigger.get("payload", {})
    top_id = payload.get("top_item_id")

    # Find matching digest item
    digest_item = {}
    for item in category.get("digest", []):
        if item.get("id") == top_id:
            digest_item = item
            break
    if not digest_item and category.get("digest"):
        digest_item = category["digest"][0]

    title = digest_item.get("title", "latest industry research")
    source = digest_item.get("source", "latest clinical journals")
    trial_n = digest_item.get("trial_n", 1000)
    segment = digest_item.get("patient_segment", "target cohort").replace("_", " ")

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, {source} ka latest update check kijiye. Aapke {segment} patients ke liye report: "
            f"{trial_n}-patient trial alerts that '{title}'. Kya main abstract detail pull karke updates "
            f"kore messages ready karu next?"
        )
    else:
        body = (
            f"{owner}, new publication in {source}. Relevant to your {segment}: "
            f"{trial_n}-patient trial showed '{title}'. Worth a look. Shall I fetch the abstract and "
            f"draft a client-education WhatsApp message for you next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": f"vera_{slug}_research_digest",
        "template_params": [owner, source, str(trial_n), segment, title],
        "rationale": f"Clinical research digest nudge using specific trial count ({trial_n}) and journal source.",
    }


def compose_regulation_change(category: dict, merchant: dict, trigger: dict) -> dict:
    slug = category.get("slug", "general")
    owner = get_owner_salutation(merchant, slug)
    payload = trigger.get("payload", {})
    top_id = payload.get("top_item_id")
    deadline = payload.get("deadline_iso", "2026-12-15")

    digest_item = {}
    for item in category.get("digest", []):
        if item.get("id") == top_id:
            digest_item = item
            break
    if not digest_item and category.get("digest"):
        digest_item = category["digest"][0]

    title = digest_item.get("title", "regulatory guidelines update")
    source = digest_item.get("source", "official authorities guidance")

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, critical compliance alert from {source}: '{title}'. "
            f"Implementation deadline {deadline} hai. Kya main compliance parameters aur team guidelines draft karu next?"
        )
    else:
        body = (
            f"{owner}, critical regulatory notice from {source}: '{title}'. "
            f"Compliance is required by {deadline}. Shall I draft standard operation guidelines for your business next?"
        )

    return {
        "body": body,
        "cta": "binary_confirm_cancel",
        "send_as": "vera",
        "template_name": f"vera_{slug}_compliance_alert",
        "template_params": [owner, source, title, deadline],
        "rationale": "Urgent compliance alert highlighting deadline and audit action.",
    }


def compose_recall_due(category: dict, merchant: dict, trigger: dict, customer: dict | None) -> dict:
    cust_name = customer.get("identity", {}).get("name", "Partner") if customer else "there"
    biz_name = merchant.get("identity", {}).get("name", "Our Clinic")
    payload = trigger.get("payload", {})

    service = payload.get("service_due", "general checkup").replace("_", " ")
    slots = payload.get("available_slots", [])

    slot1 = slots[0].get("label", "soon") if len(slots) > 0 else "upcoming weekday"
    slot2 = slots[1].get("label", "soon") if len(slots) > 1 else "upcoming weekend"

    price_str = ""
    active_offer = get_active_offer_title(merchant)
    if active_offer:
        price_str = f" we have '{active_offer}' active."

    is_hi = get_lang_pref(merchant, customer)
    if is_hi:
        body = (
            f"Hi {cust_name}, {biz_name} here. Aapka regular {service} visit due ho gaya hai.{price_str} "
            f"Apke liye 2 slots available hain: (1) {slot1} ya (2) {slot2}. Reply 1 for first slot, 2 for second slot next."
        )
    else:
        body = (
            f"Hi {cust_name}, {biz_name} clinic here. Your scheduled {service} recall is due.{price_str} "
            f"We have slots open: (1) {slot1} or (2) {slot2}. Reply 1 for first, 2 for second, or tell us a time that works next."
        )

    return {
        "body": body,
        "cta": "multi_choice_slot",
        "send_as": "merchant_on_behalf",
        "template_name": "merchant_recall_booking",
        "template_params": [cust_name, service, slot1, slot2],
        "rationale": "Client recall booking prompt utilizing actual slot options and catalog pricing.",
    }


def compose_perf_dip(category: dict, merchant: dict, trigger: dict) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))
    payload = trigger.get("payload", {})

    metric = payload.get("metric", "views")
    drop = get_clean_percentage(payload.get("delta_pct", 0.30))
    window = payload.get("window", "7d")

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, warning: listing audit check me aapke business page metrics drop paye gaye hain. "
            f"Google customer {metric} has dropped by {drop} over the last {window}. "
            f"Kya views recover karne ke liye hum search optimization push karein next?"
        )
    else:
        body = (
            f"{owner}, performance warning: our listing audit indicates customer {metric} has dropped "
            f"by {drop} over the last {window}. Let's address this. Shall we build a targeted local outreach campaign next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": "vera_performance_dip",
        "template_params": [owner, metric, drop, window],
        "rationale": "Loss aversion nudge drawing attention to active performance metric drops.",
    }


def compose_renewal_due(category: dict, merchant: dict, trigger: dict) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))
    payload = trigger.get("payload", {})

    days = payload.get("days_remaining", 10)
    plan = payload.get("plan", "Pro")
    amount = payload.get("renewal_amount", 4999)

    perf = merchant.get("performance", {})
    views = perf.get("views", 1000)
    calls = perf.get("calls", 15)

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, aapka {plan} subscription {days} dino me expire ho raha hai. Listing stats active rakhne ke "
            f"liye (last 30 days: {views} views, {calls} calls) ₹{amount} par renew karein. Kya payment checkout link build karu next?"
        )
    else:
        body = (
            f"{owner}, critical reminder: your magicpin {plan} plan expires in {days} days. Keep your listing "
            f"active (current stats: {views} views, {calls} calls). Renew now for ₹{amount}. Shall I generate the checkout link next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": "vera_renewal_nudge",
        "template_params": [owner, plan, str(days), str(amount), str(views), str(calls)],
        "rationale": "Subscription renewal nudge referencing active views and call metrics.",
    }


def compose_festival_upcoming(category: dict, merchant: dict, trigger: dict) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))
    payload = trigger.get("payload", {})

    festival = payload.get("festival", "upcoming festival")
    days = payload.get("days_until", 3)

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, {festival} me ab sirf {days} din bache hain. Google profile aur active listings par customer "
            f"festive offers push karein to capture local demand? Reply YES to check creatives next."
        )
    else:
        body = (
            f"{owner}, {festival} is in {days} days. Local search volume increases dramatically now. "
            f"Shall we publish themed updates highlighting your offer catalog next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": "vera_festival_promotion",
        "template_params": [owner, festival, str(days)],
        "rationale": "Time-sensitive festive demand outreach nudge.",
    }


def compose_wedding_package_followup(category: dict, merchant: dict, trigger: dict, customer: dict | None) -> dict:
    cust_name = customer.get("identity", {}).get("name", "there") if customer else "there"
    biz_name = merchant.get("identity", {}).get("name", "our salon")
    payload = trigger.get("payload", {})

    wedding_date = payload.get("wedding_date", "your wedding day")
    days = payload.get("days_to_wedding", 30)
    next_step = payload.get("next_step_window_open", "bridal prep package").replace("_", " ")

    is_hi = get_lang_pref(merchant, customer)
    if is_hi:
        body = (
            f"Hi {cust_name}, {biz_name} se reminder call. Aapka special day {wedding_date} ko scheduled hai "
            f"({days} days remaining). Apke scheduled program ke according '{next_step}' review setup ready hai. "
            f"Kya is week appointment confirm karein next?"
        )
    else:
        body = (
            f"Hi {cust_name}, {biz_name} greeting! With your wedding scheduled for {wedding_date} ({days} days to go), "
            f"it is time to begin your scheduled '{next_step}' package prep. Can we schedule your styling/skin prep session this week next?"
        )

    return {
        "body": body,
        "cta": "open_ended",
        "send_as": "merchant_on_behalf",
        "template_name": "merchant_wedding_followup",
        "template_params": [cust_name, wedding_date, str(days), next_step],
        "rationale": "High-intent event sequence follow-up nudge.",
    }


def compose_curious_ask_due(category: dict, merchant: dict, trigger: dict) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, quick audit check. Aapki business location par is week customers kis specific service "
            f"ki demand sabse zyada kar rahe hain? Hume batayein, taaki hum customized google updates publish kar sakein next."
        )
    else:
        body = (
            f"{owner}, listing optimization inquiry: what has been the most-requested service or treatment "
            f"at your business location this week? Share with us, and we'll draft Google Business Profile posts highlighting it next."
        )

    return {
        "body": body,
        "cta": "open_ended",
        "send_as": "vera",
        "template_name": "vera_curious_inquiry",
        "template_params": [owner],
        "rationale": "Curiosity and engagement-building functional query for listing details.",
    }


def compose_winback_eligible(category: dict, merchant: dict, trigger: dict) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))
    payload = trigger.get("payload", {})

    days = payload.get("days_since_expiry", 30)
    dip = get_clean_percentage(payload.get("perf_dip_pct", 0.25))
    lapsed = payload.get("lapsed_customers_added_since_expiry", 10)

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, subscription end huye {days} din ho chuke hain, jisse location metrics {dip} drop huye hain. "
            f"However, we identified {lapsed} lapsed customers who visited recently. "
            f"Kya unhe winback message details broadcast karein next?"
        )
    else:
        body = (
            f"{owner}, your plan expired {days} days ago, causing profile views to drop by {dip}. "
            f"Meanwhile, {lapsed} inactive clients are eligible for targeted winback. "
            f"Shall we launch a automated re-engagement campaign to bring them back next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": "vera_plan_winback",
        "template_params": [owner, str(days), dip, str(lapsed)],
        "rationale": "Loss aversion pitch indicating performance decline coupled with client winback opportunities.",
    }


def compose_ipl_match_today(category: dict, merchant: dict, trigger: dict) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))
    payload = trigger.get("payload", {})

    match = payload.get("match", "today's IPL match")
    venue = payload.get("venue", "local stadium")
    city = payload.get("city", "your city")

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, today {city} at {venue} me {match} matches scheduled hain. Game volume targets check "
            f"kijiye: order margins spike high around evening. Kya match-special discount updates page par push karein next?"
        )
    else:
        body = (
            f"{owner}, today {match} is playing in {city} at {venue}. Game nights historically drive a spike "
            f"in food and beverage searches. Shall we schedule a match-special broadcast of your active offers next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": "vera_ipl_promotion",
        "template_params": [owner, match, venue, city],
        "rationale": "Event-driven local delivery spike promotional nudge.",
    }


def compose_review_theme_emerged(category: dict, merchant: dict, trigger: dict) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))
    payload = trigger.get("payload", {})

    theme = payload.get("theme", "service delay").replace("_", " ")
    occurrences = payload.get("occurrences_30d", 3)
    quote = payload.get("common_quote", "average response delay")

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, customer sentiment feedback alerts: '{theme}' issue has emerged from {occurrences} reviews "
            f"this week (e.g. '{quote}'). Shall we draft a Google update showcasing your updated timing/SOP to address this next?"
        )
    else:
        body = (
            f"{owner}, customer sentiment alert: '{theme}' has been mentioned in {occurrences} reviews "
            f"recently (e.g. '{quote}'). Shall we publish a proactive update on your profile highlighting improvements next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": "vera_review_feedback",
        "template_params": [owner, theme, str(occurrences), quote],
        "rationale": "Alerts merchant to critical negative feedback patterns and offers resolution.",
    }


def compose_milestone_reached(category: dict, merchant: dict, trigger: dict) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))
    payload = trigger.get("payload", {})

    metric = payload.get("metric", "review_count").replace("_", " ")
    val = payload.get("value_now", 99)
    milestone = payload.get("milestone_value", 100)
    diff = max(1, milestone - val)

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, congratulations! Aapka business location page check kijiye. Google listing has reached "
            f"{val} reviews — only {diff} ratings away from your milestone {milestone} target. "
            f"Kya celebratory review request link draft karke share karein next?"
        )
    else:
        body = (
            f"{owner}, congratulations! Your Google listing has reached {val} reviews — just {diff} away "
            f"from your target of {milestone}. Shall we compose a review-request broadcast to secure this milestone next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": "vera_milestone_alert",
        "template_params": [owner, metric, str(val), str(milestone), str(diff)],
        "rationale": "Social proof and achievement milestone nudge.",
    }


def compose_active_planning_intent(category: dict, merchant: dict, trigger: dict) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))
    payload = trigger.get("payload", {})
    topic = payload.get("intent_topic", "services update").replace("_", " ")

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, regarding '{topic}': Program outline is compiled and ready on Google Posts dashboard. "
            f"Shall we proceed with publishing this update next?"
        )
    else:
        body = (
            f"{owner}, regarding your interest in '{topic}': I have finalized the draft updates and catalog inputs. "
            f"Shall we publish the changes to your business profile next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": "vera_intent_actioning",
        "template_params": [owner, topic],
        "rationale": "Actioning planning request directly based on user's previous explicit request.",
    }


def compose_seasonal_perf_dip(category: dict, merchant: dict, trigger: dict) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))
    payload = trigger.get("payload", {})

    metric = payload.get("metric", "views")
    dip = get_clean_percentage(payload.get("delta_pct", 0.30))
    season = payload.get("season_note", "seasonal period").replace("_", " ")

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, listing health report indicates a seasonal drop. Due to {season}, location page "
            f"{metric} has decreased by {dip}. Peers in the region see similar patterns. "
            f"Kya hum customer loyalty campaign setup start karein next?"
        )
    else:
        body = (
            f"{owner}, listing health update: due to {season}, customer {metric} has dropped by {dip}. "
            f"This is inline with vertical trends. Shall we launch a local retention campaign to offset this drop next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": "vera_seasonal_dip",
        "template_params": [owner, metric, dip, season],
        "rationale": "Seasonal decline alert accompanied by peer median context.",
    }


def compose_customer_lapsed_hard(category: dict, merchant: dict, trigger: dict, customer: dict | None) -> dict:
    cust_name = customer.get("identity", {}).get("name", "there") if customer else "there"
    biz_name = merchant.get("identity", {}).get("name", "our studio")
    payload = trigger.get("payload", {})

    days = payload.get("days_since_last_visit", 60)
    focus = payload.get("previous_focus", "fitness/beauty program").replace("_", " ")

    is_hi = get_lang_pref(merchant, customer)
    if is_hi:
        body = (
            f"Hi {cust_name}, {biz_name} here! Hame missed you — it has been {days} days since your last visit. "
            f"Ready to resume your {focus} routine? Tell us what slot works for you this week next."
        )
    else:
        body = (
            f"Hi {cust_name}, {biz_name} greeting! We've missed you — it's been {days} days since we last saw you. "
            f"Ready to resume your {focus} routine? Let us know what time works best for you this week next."
        )

    return {
        "body": body,
        "cta": "open_ended",
        "send_as": "merchant_on_behalf",
        "template_name": "merchant_client_winback",
        "template_params": [cust_name, str(days), focus],
        "rationale": "High-value winback outreach targeting lost customer preferences.",
    }


def compose_trial_followup(category: dict, merchant: dict, trigger: dict, customer: dict | None) -> dict:
    cust_name = customer.get("identity", {}).get("name", "there") if customer else "there"
    biz_name = merchant.get("identity", {}).get("name", "our studio")
    payload = trigger.get("payload", {})
    date = payload.get("trial_date", "recently")

    is_hi = get_lang_pref(merchant, customer)
    if is_hi:
        body = (
            f"Hi {cust_name}, {biz_name} here! Hope you enjoyed your free trial on {date}. "
            f"Aage schedule plan discuss karne ke liye kya hum next session book karein next?"
        )
    else:
        body = (
            f"Hi {cust_name}, {biz_name} here! We hope you enjoyed your trial session on {date}. "
            f"Are you ready to lock in your program schedule? Shall we book your next training session next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "merchant_on_behalf",
        "template_name": "merchant_trial_followup",
        "template_params": [cust_name, date],
        "rationale": "Low friction trial conversion follow-up.",
    }


def compose_supply_alert(category: dict, merchant: dict, trigger: dict) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))
    payload = trigger.get("payload", {})

    molecule = payload.get("molecule", "chemical supply")
    mfr = payload.get("manufacturer", "Manufacturer")
    batches = ", ".join(payload.get("affected_batches", ["batch"]))

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, safety recall warning: {mfr} has recalled batches ({batches}) of {molecule}. "
            f"Please verify your current inventory stock immediately. official guidelines load karne ke liye verify YES karein next."
        )
    else:
        body = (
            f"{owner}, critical safety warning: {mfr} has issued a recall for batches ({batches}) of {molecule}. "
            f"Please check your stock logs immediately. Should I retrieve official regulatory details next?"
        )

    return {
        "body": body,
        "cta": "binary_confirm_cancel",
        "send_as": "vera",
        "template_name": "vera_supply_recall",
        "template_params": [owner, mfr, batches, molecule],
        "rationale": "High-priority compliance safety alert targeting warehouse stock.",
    }


def compose_chronic_refill_due(category: dict, merchant: dict, trigger: dict, customer: dict | None) -> dict:
    cust_name = customer.get("identity", {}).get("name", "there") if customer else "there"
    biz_name = merchant.get("identity", {}).get("name", "Pharmacy")
    payload = trigger.get("payload", {})

    molecules = ", ".join(payload.get("molecule_list", ["prescriptions"]))
    expiry = payload.get("stock_runs_out_iso", "upcoming days")
    if "t" in expiry.lower():
        expiry = expiry.split("T")[0]

    is_hi = get_lang_pref(merchant, customer)
    if is_hi:
        body = (
            f"Hi {cust_name}, {biz_name} updates: aapki medicine supply ({molecules}) is running out on {expiry}. "
            f"Prescriptions refill prepare karke home address par dispatch karein next? Confirm YES."
        )
    else:
        body = (
            f"Hi {cust_name}, {biz_name} reminder: your recurring supply of ({molecules}) is due to run out "
            f"on {expiry}. Shall we pack your regular refill and ship to your saved address next?"
        )

    return {
        "body": body,
        "cta": "binary_confirm_cancel",
        "send_as": "merchant_on_behalf",
        "template_name": "merchant_refill_reminder",
        "template_params": [cust_name, molecules, expiry],
        "rationale": "Convenience-focused chronic refill reminder prompt.",
    }


def compose_category_seasonal(category: dict, merchant: dict, trigger: dict) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))
    payload = trigger.get("payload", {})

    season = payload.get("season", "seasonal cycle").replace("_", " ")
    trends = payload.get("trends", ["high search items"])
    trend1 = trends[0].replace("_", " ") if len(trends) > 0 else "demand shifts"
    trend2 = trends[1].replace("_", " ") if len(trends) > 1 else "inventory needs"

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, {season} demand shifts check kijiye: listings queries like '{trend1}' and '{trend2}' are rising. "
            f"Kya hum products updates profile posts par schedule karein next? Reply YES to draft."
        )
    else:
        body = (
            f"{owner}, summer inventory report: online queries for '{trend1}' and '{trend2}' have spiked locally. "
            f"Shall we update your digital catalog and profile description to highlight these next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": "vera_seasonal_demand",
        "template_params": [owner, season, trend1, trend2],
        "rationale": "Category-specific search trend insight nudge.",
    }


def compose_gbp_unverified(category: dict, merchant: dict, trigger: dict) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))
    payload = trigger.get("payload", {})

    path = payload.get("verification_path", "postal code verification").replace("_", " ")
    uplift = get_clean_percentage(payload.get("estimated_uplift_pct", 0.30))

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, aapka business location profile Google search par unverified status show ho raha hai. "
            f"Verify karne se listing impressions typically {uplift} increase hote hain. "
            f"Kya {path} ke through verification support link build karu next?"
        )
    else:
        body = (
            f"{owner}, your business location profile is unverified on Google. Verified listings secure "
            f"{uplift} higher average customer queries. Shall we trigger the {path} verification workflow next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": "vera_verification_flow",
        "template_params": [owner, path, uplift],
        "rationale": "Immediate business profile listing health issue alert.",
    }


def compose_cde_opportunity(category: dict, merchant: dict, trigger: dict) -> dict:
    slug = category.get("slug", "general")
    owner = get_owner_salutation(merchant, slug)
    payload = trigger.get("payload", {})

    credits = payload.get("credits", 2)
    fee = payload.get("fee", "free for members")

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, IDA local seminar details load ho gaye hain. Attendees will receive {credits} CDE credit points. "
            f"Registration details ({fee}) check karke checkout link share karu next?"
        )
    else:
        body = (
            f"{owner}, upcoming IDA seminar offers {credits} CDE certification hours. Fees: {fee}. "
            f"Great opportunity to build professional credentials. Shall I retrieve the registration link next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": f"vera_{slug}_cde_event",
        "template_params": [owner, str(credits), fee],
        "rationale": "Professional education opportunities alert.",
    }


def compose_competitor_opened(category: dict, merchant: dict, trigger: dict) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))
    payload = trigger.get("payload", {})

    competitor = payload.get("competitor_name", "new competitor")
    dist = payload.get("distance_km", 1.0)
    offer = payload.get("their_offer", "special discount")

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, competitive alert: new operator '{competitor}' has opened within {dist}km and is promoting '{offer}'. "
            f"Local traffic protect karne ke liye kya aapke special parameters profile posts par highlight karein next?"
        )
    else:
        body = (
            f"{owner}, competitive warning: a new location '{competitor}' has opened {dist}km from your premises, "
            f"offering '{offer}'. Let's protect your local search visibility. Shall we publish fresh updates showcasing your unique services next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": "vera_competitor_alert",
        "template_params": [owner, competitor, str(dist), offer],
        "rationale": "Competitive intrusion threat alert leveraging loss aversion.",
    }


def compose_perf_spike(category: dict, merchant: dict, trigger: dict) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))
    payload = trigger.get("payload", {})

    metric = payload.get("metric", "views")
    spike = get_clean_percentage(payload.get("delta_pct", 0.15))
    driver = payload.get("likely_driver", "recent post").replace("_", " ")

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, congratulations! Aapka performance list checked: metrics for {metric} spiked up by {spike} "
            f"recently, likely driven by {driver}. Momentum boost maintain karne ke liye and fresh updates create karein next?"
        )
    else:
        body = (
            f"{owner}, congratulations! Performance report indicates customer {metric} spiked up by {spike} "
            f"this week, likely driven by '{driver}'. Let's lock in this growth. Shall we publish similar content next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": "vera_performance_spike",
        "template_params": [owner, metric, spike, driver],
        "rationale": "Positive reinforcement social proof nudge celebrating growth stats.",
    }


def compose_dormant_with_vera(category: dict, merchant: dict, trigger: dict) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))
    payload = trigger.get("payload", {})
    days = payload.get("days_since_last_merchant_message", 30)

    is_hi = get_lang_pref(merchant, None)
    if is_hi:
        body = (
            f"{owner}, listing updates missed! {days} dino se location pages optimize nahi kiya gaya hai. "
            f"Active listings check options ready hain. Kya active offers showcase updates page par push karein next?"
        )
    else:
        body = (
            f"{owner}, listing updates missed! It's been {days} days since we last refreshed your Google posts. "
            f"Keep your profile active to secure search ranking. Shall we publish some fresh product features this week next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": "vera_dormancy_alert",
        "template_params": [owner, str(days)],
        "rationale": "Profile audit drop alert highlighting inactivity period.",
    }


def compose_appointment_tomorrow(category: dict, merchant: dict, trigger: dict, customer: dict | None) -> dict:
    cust_name = customer.get("identity", {}).get("name", "there") if customer else "there"
    biz_name = merchant.get("identity", {}).get("name", "our clinic/studio")

    is_hi = get_lang_pref(merchant, customer)
    if is_hi:
        body = (
            f"Hi {cust_name}, quick booking reminder from {biz_name}. Kal aapki appointment scheduled hai. "
            f"Please confirm if you are attending next? Reply YES or NO."
        )
    else:
        body = (
            f"Hi {cust_name}, booking reminder from {biz_name}. You have an appointment scheduled for tomorrow. "
            f"Please reply YES to confirm your attendance, or NO to cancel next."
        )

    return {
        "body": body,
        "cta": "binary_confirm_cancel",
        "send_as": "merchant_on_behalf",
        "template_name": "merchant_appointment_reminder",
        "template_params": [cust_name],
        "rationale": "High-value customer retention booking reminder.",
    }


def compose_generic_fallback(category: dict, merchant: dict, trigger: dict, customer: dict | None) -> dict:
    owner = get_owner_salutation(merchant, category.get("slug", "general"))
    kind = trigger.get("kind", "updates")

    is_hi = get_lang_pref(merchant, customer)
    if is_hi:
        body = (
            f"{owner}, business location checklist ready hai relative to {kind}. Google rankings secure "
            f"rakhne ke liye listing changes deploy karein next? Reply YES to verify drafts."
        )
    else:
        body = (
            f"{owner}, optimization check: custom listing optimizations are ready regarding '{kind}'. "
            f"Keep your local search placement active. Shall we draft updates for your dashboard next?"
        )

    return {
        "body": body,
        "cta": "binary_yes_no",
        "send_as": "vera",
        "template_name": "vera_generic_fallback",
        "template_params": [owner, kind],
        "rationale": "Defensive fallback strategy ensuring standard audit outreach when trigger shape is unique.",
    }
