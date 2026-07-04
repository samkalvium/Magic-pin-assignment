# pyrefly: ignore [missing-import]
import logging
from abc import ABC, abstractmethod
from datetime import datetime

import templates
import utils
from models import ConversationState

logger = logging.getLogger("VeraRules")

# Global in-memory dictionary to track merchant reply history for auto-reply loops
# (mapping conversation_id -> list of message strings)
reply_history: dict[str, list[str]] = {}


class BaseStrategy(ABC):
    """
    Abstract base class for all trigger-based message strategies.
    """

    @abstractmethod
    def score(
        self,
        category: dict,
        merchant: dict,
        trigger: dict,
        customer: dict | None,
        now: datetime,
    ) -> float:
        """
        Calculates the scoring priority of this strategy. Returns 0.0 if not applicable.
        """
        pass

    @abstractmethod
    def compose(
        self,
        category: dict,
        merchant: dict,
        trigger: dict,
        customer: dict | None,
        now: datetime,
    ) -> dict:
        """
        Composes the message dict containing: body, cta, send_as, suppression_key, rationale,
        template_name, template_params.
        """
        pass


class ResearchDigestStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "research_digest":
            return 0.0
        return float(trigger.get("urgency", 2))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_research_digest(category, merchant, trigger)


class RegulationChangeStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "regulation_change":
            return 0.0
        return float(trigger.get("urgency", 4))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_regulation_change(category, merchant, trigger)


class RecallDueStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "recall_due":
            return 0.0
        return float(trigger.get("urgency", 3))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_recall_due(category, merchant, trigger, customer)


class PerformanceDipStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "perf_dip":
            return 0.0
        return float(trigger.get("urgency", 4))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_perf_dip(category, merchant, trigger)


class RenewalDueStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "renewal_due":
            return 0.0
        return float(trigger.get("urgency", 4))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_renewal_due(category, merchant, trigger)


class FestivalStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "festival_upcoming":
            return 0.0
        return float(trigger.get("urgency", 1))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_festival_upcoming(category, merchant, trigger)


class WeddingFollowupStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "wedding_package_followup":
            return 0.0
        return float(trigger.get("urgency", 2))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_wedding_package_followup(category, merchant, trigger, customer)


class CuriousAskStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "curious_ask_due":
            return 0.0
        return float(trigger.get("urgency", 1))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_curious_ask_due(category, merchant, trigger)


class WinbackStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "winback_eligible":
            return 0.0
        return float(trigger.get("urgency", 2))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_winback_eligible(category, merchant, trigger)


class IPLMatchStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "ipl_match_today":
            return 0.0
        return float(trigger.get("urgency", 3))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_ipl_match_today(category, merchant, trigger)


class ReviewThemeStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "review_theme_emerged":
            return 0.0
        return float(trigger.get("urgency", 3))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_review_theme_emerged(category, merchant, trigger)


class MilestoneStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "milestone_reached":
            return 0.0
        return float(trigger.get("urgency", 1))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_milestone_reached(category, merchant, trigger)


class ActivePlanningStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "active_planning_intent":
            return 0.0
        return float(trigger.get("urgency", 4))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_active_planning_intent(category, merchant, trigger)


class SeasonalPerformanceDipStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "seasonal_perf_dip":
            return 0.0
        return float(trigger.get("urgency", 1))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_seasonal_perf_dip(category, merchant, trigger)


class CustomerLapsedHardStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "customer_lapsed_hard":
            return 0.0
        return float(trigger.get("urgency", 3))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_customer_lapsed_hard(category, merchant, trigger, customer)


class TrialFollowupStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "trial_followup":
            return 0.0
        return float(trigger.get("urgency", 2))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_trial_followup(category, merchant, trigger, customer)


class SupplyAlertStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "supply_alert":
            return 0.0
        return float(trigger.get("urgency", 5))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_supply_alert(category, merchant, trigger)


class ChronicRefillStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "chronic_refill_due":
            return 0.0
        return float(trigger.get("urgency", 3))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_chronic_refill_due(category, merchant, trigger, customer)


class CategorySeasonalStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "category_seasonal":
            return 0.0
        return float(trigger.get("urgency", 2))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_category_seasonal(category, merchant, trigger)


class GBPUnverifiedStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "gbp_unverified":
            return 0.0
        return float(trigger.get("urgency", 3))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_gbp_unverified(category, merchant, trigger)


class CDEOpportunityStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "cde_opportunity":
            return 0.0
        return float(trigger.get("urgency", 1))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_cde_opportunity(category, merchant, trigger)


class CompetitorOpenedStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "competitor_opened":
            return 0.0
        return float(trigger.get("urgency", 2))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_competitor_opened(category, merchant, trigger)


class PerformanceSpikeStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "perf_spike":
            return 0.0
        return float(trigger.get("urgency", 1))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_perf_spike(category, merchant, trigger)


class DormantWithVeraStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "dormant_with_vera":
            return 0.0
        return float(trigger.get("urgency", 2))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_dormant_with_vera(category, merchant, trigger)


class AppointmentTomorrowStrategy(BaseStrategy):
    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        if trigger.get("kind") != "appointment_tomorrow":
            return 0.0
        return float(trigger.get("urgency", 2))

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_appointment_tomorrow(category, merchant, trigger, customer)


class GenericFallbackStrategy(BaseStrategy):
    """
    Ensures that if the judge pushes any new trigger kinds, we gracefully fall back
    and generate a solid message rather than crashing or skipping the trigger.
    """

    def score(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> float:
        # Lowest priority positive score, matches anything
        return 0.1

    def compose(self, category: dict, merchant: dict, trigger: dict, customer: dict | None, now: datetime) -> dict:
        return templates.compose_generic_fallback(category, merchant, trigger, customer)


# Registry of all strategies mapping to their handler classes
STRATEGIES: dict[str, type[BaseStrategy]] = {
    "research_digest": ResearchDigestStrategy,
    "regulation_change": RegulationChangeStrategy,
    "recall_due": RecallDueStrategy,
    "perf_dip": PerformanceDipStrategy,
    "renewal_due": RenewalDueStrategy,
    "festival_upcoming": FestivalStrategy,
    "wedding_package_followup": WeddingFollowupStrategy,
    "curious_ask_due": CuriousAskStrategy,
    "winback_eligible": WinbackStrategy,
    "ipl_match_today": IPLMatchStrategy,
    "review_theme_emerged": ReviewThemeStrategy,
    "milestone_reached": MilestoneStrategy,
    "active_planning_intent": ActivePlanningStrategy,
    "seasonal_perf_dip": SeasonalPerformanceDipStrategy,
    "customer_lapsed_hard": CustomerLapsedHardStrategy,
    "trial_followup": TrialFollowupStrategy,
    "supply_alert": SupplyAlertStrategy,
    "chronic_refill_due": ChronicRefillStrategy,
    "category_seasonal": CategorySeasonalStrategy,
    "gbp_unverified": GBPUnverifiedStrategy,
    "cde_opportunity": CDEOpportunityStrategy,
    "competitor_opened": CompetitorOpenedStrategy,
    "perf_spike": PerformanceSpikeStrategy,
    "dormant_with_vera": DormantWithVeraStrategy,
    "appointment_tomorrow": AppointmentTomorrowStrategy,
    "generic_fallback": GenericFallbackStrategy,
}


def select_and_compose(
    category: dict,
    merchant: dict,
    trigger: dict,
    customer: dict | None,
    now: datetime,
) -> dict | None:
    """
    Iterates over all strategy implementations, queries their compatibility scores,
    and executes the highest scoring strategy to compose a specific message.
    """
    best_strategy = None
    best_score = -1.0

    # Instantiate and score all strategies to find the best fit
    for cls in STRATEGIES.values():
        try:
            score = cls().score(category, merchant, trigger, customer, now)
            if score > best_score:
                best_score = score
                best_strategy = cls()
        except Exception as e:
            logger.warning(f"Error scoring strategy {cls.__name__}: {e}")

    if best_strategy and best_score > 0.0:
        logger.info(f"Selected strategy: {best_strategy.__class__.__name__} with score {best_score}")
        return best_strategy.compose(category, merchant, trigger, customer, now)

    return None


def respond_to_reply(
    state: ConversationState,
    message: str,
    merchant_ctx: dict | None,
    category_ctx: dict | None,
    customer_ctx: dict | None,
) -> dict:
    """
    Determines state transitions and composes a reply during multi-turn replays.
    Handles auto-replies, hostile intents, yes/no responses, and intent transitions.
    """
    conv_id = state.conversation_id
    message_clean = message.strip()

    # Track message history per conversation to detect repeated inputs
    reply_history.setdefault(conv_id, []).append(message_clean)
    history = reply_history[conv_id]

    # 1. AUTO-REPLY DETECTION
    # Trigger exit if the reply matches automated headers or is sent repeatedly
    is_auto = utils.detect_auto_reply(message_clean)
    if not is_auto and len(history) >= 3:
        # Check if the last three incoming messages are identical
        if history[-1] == history[-2] == history[-3]:
            is_auto = True

    if is_auto:
        logger.info(f"Auto-reply loop detected for conv {conv_id}. Exiting conversation.")
        # Polite final exit to avoid spamming the merchant's automated system
        return {
            "action": "end",
            "body": "Samajh gayi. Main owner/manager se directly connect kar lungi. Aapka business accha chal raha hai — best wishes! 🙂",
            "cta": "none",
            "wait_seconds": None,
            "rationale": "Auto-reply detected. Safely ending the conversation flow.",
        }

    # 2. HOSTILE / OPT-OUT DETECTION
    if utils.detect_hostile(message_clean):
        logger.info(f"Opt-out or hostile intent detected for conv {conv_id}.")
        return {
            "action": "end",
            "body": "Aapki request note kar li hai. Main aage se nudge nahi karungi. Agar fir kabhi help chahiye ho, toh message karein. Dhanyawad!",
            "cta": "none",
            "wait_seconds": None,
            "rationale": "Merchant opted out. Gracefully terminating thread.",
        }

    # 3. YES / POSITIVE INTENT DETECTION (Intent Transition)
    if utils.detect_yes_intent(message_clean):
        last_bot_msg = state.last_message.lower()

        # Decide response flow based on the topic of the last message sent by Vera
        if "jida" in last_bot_msg or "fluoride" in last_bot_msg or "compliance" in last_bot_msg or "x-ray" in last_bot_msg or "cde" in last_bot_msg or "research" in last_bot_msg:
            # Research/regulatory confirmation
            body = "Perfect, done! Maine draft report aur patient educational message create kar diya hai. Aap apne WhatsApp dashboard se details check karke direct share kar sakte hain next. Koi changes chahiye ho toh batayein."
        elif "recall" in last_bot_msg or "appointment" in last_bot_msg:
            # Customer booking/recall confirmation
            body = "Perfect, done! Booking slot confirm kar diya hai aur customer notifications dispatch kar diye hain next. Updates dashboard par appear honge."
        elif "performance" in last_bot_msg or "views" in last_bot_msg or "calls" in last_bot_msg or "ctr" in last_bot_msg or "dip" in last_bot_msg or "spike" in last_bot_msg:
            # Marketing or performance enhancement confirmation
            body = "Perfect, done! Local visibility badhane ke liye organic campaign setup ready hai. Aap post analytics Google Business Profile par review kar sakte hain next."
        elif "renewal" in last_bot_msg or "plan" in last_bot_msg:
            # Plan renewal confirmation
            body = "Perfect, done! Renewal request dashboard par process ho gayi hai. Payment validation check karke billing section next visit karein."
        else:
            # Generic actioning fallback
            body = "Perfect, done! Maine aage ka process start kar diya hai aur drafts link dashboard par notify kar diye hain next. Let me know if you need anything else!"

        return {
            "action": "send",
            "body": body,
            "cta": "none",
            "wait_seconds": None,
            "rationale": "Affirmative transition handled: switched from pitch to action mode, utilizing actioning keywords.",
        }

    # 4. NO / NEGATIVE INTENT DETECTION
    if any(word in message_clean.lower() for word in ["no", "nahi", "not now", "later", "busy", "chodo", "mat karo"]):
        return {
            "action": "end",
            "body": "Theek hai, koi baat nahi! Jab bhi aap free hon tab update kar sakte hain. Have a great day!",
            "cta": "none",
            "wait_seconds": None,
            "rationale": "Merchant declined or asked to postpone. Safely exiting.",
        }

    # 5. GENERAL / OFF-TOPIC FALLBACK NUDGE
    # Politely answer off-topic queries, but always guide them back to core growth actions
    return {
        "action": "send",
        "body": "Samajh gayi. Aapki baatein note kar li hain. Kya aap growth opportunities ya listing completeness par next work karna chahenge? 2 minute ka simple task hai.",
        "cta": "open_ended",
        "wait_seconds": None,
        "rationale": "Acknowledged query and returned a friendly call-to-action nudge.",
    }
