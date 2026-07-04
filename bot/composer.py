# pyrefly: ignore [missing-import]
import logging
from datetime import datetime
from typing import Any

from models import (
    ConversationState,
    ReplyRequest,
    ReplyResponse,
    TickRequest,
    TickResponse,
    VeraAction,
)
from storage import ContextStore

# Set up logging for debugging production-quality runs
logger = logging.getLogger("VeraComposer")
logging.basicConfig(level=logging.INFO)


class VeraComposer:
    """
    Orchestration layer that manages conversation state, processes ticks,
    deduplicates actions, and dispatches replies to the rule/strategy engine.
    """

    def __init__(self, store: ContextStore) -> None:
        """
        Initializes the composer with a reference to the central context store
        and sets up in-memory trackers for conversation state and suppression.
        """
        self.store = store
        self.conversations: dict[str, ConversationState] = {}
        self.sent_suppression_keys: set[str] = set()

    def handle_tick(self, request: TickRequest) -> TickResponse:
        """
        Processes a periodic tick event. Evaluates available active triggers,
        checks suppression keys to prevent spam/duplicate outreach, scores
        applicable strategies, and returns high-priority message actions.
        """
        # Local import to prevent circular dependency since rules.py imports templates
        import rules

        actions: list[VeraAction] = []
        sent_in_this_tick: set[tuple[str, str]] = set()  # (merchant_id, conversation_id)

        for trigger_id in request.available_triggers:
            # 1. Retrieve the trigger context
            trigger = self.store.get("trigger", trigger_id)
            if not trigger:
                logger.warning(f"Trigger {trigger_id} not found in store.")
                continue

            # 2. Extract scope-defining identifiers safely
            merchant_id = trigger.get("merchant_id")
            customer_id = trigger.get("customer_id")
            kind = trigger.get("kind", "unknown")
            suppression_key = trigger.get("suppression_key") or f"{kind}:{merchant_id}:{trigger_id}"

            if not merchant_id:
                logger.warning(f"Trigger {trigger_id} has no merchant_id.")
                continue

            # 3. Check suppression to avoid repeating messages
            if suppression_key in self.sent_suppression_keys:
                logger.info(f"Trigger {trigger_id} suppressed by key: {suppression_key}")
                continue

            # 4. Retrieve merchant and vertical category contexts
            merchant = self.store.get("merchant", merchant_id)
            if not merchant:
                logger.warning(f"Merchant {merchant_id} not found in store for trigger {trigger_id}.")
                continue

            category_slug = merchant.get("category_slug")
            if not category_slug:
                logger.warning(f"Merchant {merchant_id} has no category_slug.")
                continue

            category = self.store.get("category", category_slug)
            if not category:
                logger.warning(f"Category {category_slug} not found in store for merchant {merchant_id}.")
                continue

            # 5. Retrieve optional customer context
            customer = None
            if customer_id:
                customer = self.store.get("customer", customer_id)
                if not customer:
                    logger.warning(f"Customer {customer_id} not found in store for trigger {trigger_id}.")

            # 6. Evaluate and compose the best action via Strategy Engine
            try:
                composed = rules.select_and_compose(
                    category=category,
                    merchant=merchant,
                    trigger=trigger,
                    customer=customer,
                    now=request.now,
                )
            except Exception as e:
                logger.exception(f"Error evaluating strategies for trigger {trigger_id}: {e}")
                composed = None

            if not composed:
                # Strategy engine decided not to send anything for this trigger
                continue

            # 7. Extract composition outputs
            body = composed.get("body")
            cta = composed.get("cta", "none")
            send_as = composed.get("send_as", "vera")
            rationale = composed.get("rationale", "")
            template_name = composed.get("template_name", "generic_template_v1")
            template_params = composed.get("template_params", [])

            # Generate or reuse conversation ID
            conversation_id = composed.get("conversation_id")
            if not conversation_id:
                if customer_id:
                    conversation_id = f"conv_{merchant_id}_{customer_id}_{trigger_id}"
                else:
                    conversation_id = f"conv_{merchant_id}_{trigger_id}"

            # Ensure we only send one message per merchant/conversation pair per tick
            pair = (merchant_id, conversation_id)
            if pair in sent_in_this_tick:
                logger.info(f"Skipping duplicate action for {pair} in this tick.")
                continue

            # 8. Construct the final VeraAction response model
            action = VeraAction(
                conversation_id=conversation_id,
                merchant_id=merchant_id,
                customer_id=customer_id,
                send_as=send_as,
                trigger_id=trigger_id,
                template_name=template_name,
                template_params=template_params,
                body=body,
                cta=cta,
                suppression_key=suppression_key,
                rationale=rationale,
            )

            actions.append(action)
            sent_in_this_tick.add(pair)
            self.sent_suppression_keys.add(suppression_key)

            # Initialize or update conversation state in memory
            self.conversations[conversation_id] = ConversationState(
                conversation_id=conversation_id,
                merchant_id=merchant_id,
                customer_id=customer_id,
                last_message=body,
                turn_number=1,
                suppressed=False,
            )

        return TickResponse(actions=actions)

    def handle_reply(self, request: ReplyRequest) -> ReplyResponse:
        """
        Processes an incoming response from a merchant or customer, maintains state
        transitions (e.g. turn numbers, auto-replies, actions, wait state, end state),
        and yields appropriate follow-up actions.
        """
        import rules

        conv_id = request.conversation_id
        merchant_id = request.merchant_id
        customer_id = request.customer_id

        # 1. Retrieve or initialize the conversation state
        state = self.conversations.get(conv_id)
        if not state:
            state = ConversationState(
                conversation_id=conv_id,
                merchant_id=merchant_id,
                customer_id=customer_id,
                last_message="",
                turn_number=request.turn_number - 1,
                suppressed=False,
            )
            self.conversations[conv_id] = state

        # Always update current turn number to match the request
        state.turn_number = request.turn_number

        # 2. Retrieve contexts needed for response logic
        merchant = self.store.get("merchant", merchant_id)
        merchant_name = merchant_id
        category_slug = ""
        category = None

        if merchant:
            category_slug = merchant.get("category_slug", "")
            category = self.store.get("category", category_slug) if category_slug else None
        else:
            logger.warning(f"Merchant {merchant_id} context missing during reply handle.")

        customer = None
        if customer_id:
            customer = self.store.get("customer", customer_id)

        # 3. Call the rules engine to determine the response
        try:
            response_dict = rules.respond_to_reply(
                state=state,
                message=request.message,
                merchant_ctx=merchant,
                category_ctx=category,
                customer_ctx=customer,
            )
        except Exception as e:
            logger.exception(f"Error composing reply response for conv {conv_id}: {e}")
            response_dict = {
                "action": "end",
                "body": None,
                "cta": None,
                "wait_seconds": None,
                "rationale": f"Internal error during reply processing: {e}",
            }

        # 4. Update state with last message if sent
        if response_dict.get("action") == "send" and response_dict.get("body"):
            state.last_message = response_dict["body"]
        elif response_dict.get("action") == "end":
            state.suppressed = True

        # 5. Build and return Pydantic ReplyResponse model
        return ReplyResponse(
            action=response_dict.get("action", "wait"),
            body=response_dict.get("body"),
            cta=response_dict.get("cta"),
            wait_seconds=response_dict.get("wait_seconds"),
            rationale=response_dict.get("rationale", "No rationale provided"),
        )
