import re


def detect_auto_reply(message: str) -> bool:
    """
    Checks if the incoming message is a typical automated out-of-office,
    busy, or WhatsApp Business canned auto-reply message.
    """
    msg_lower = message.lower().strip()

    # List of common english and hindi auto-reply signatures
    auto_reply_keywords = [
        "thank you for contacting",
        "thanks for contacting",
        "automated response",
        "automated assistant",
        "auto response",
        "auto-response",
        "canned response",
        "respond shortly",
        "will get back to you",
        "we will get back",
        "busy right now",
        "out of office",
        "leave a message",
        "bahut-bahut shukriya",
        "jaankari ke liye",
        "sujhaav hamari team",
        "automated message",
        "currently unavailable",
        "auto reply",
        "auto-reply",
    ]

    for kw in auto_reply_keywords:
        if kw in msg_lower:
            return True

    # Regex search for typical prefix templates e.g. "Hi! Thank you..."
    # or bracketed/canned notifications
    auto_patterns = [
        r"^thank\s+you\s+for\s+your\s+message",
        r"^thanks\s+for\s+reaching\s+out",
        r"^hello!\s+we\s+are\s+currently\s+closed",
        r"automated\s+system",
    ]

    for pattern in auto_patterns:
        if re.search(pattern, msg_lower):
            return True

    return False


def detect_hostile(message: str) -> bool:
    """
    Checks if the merchant/customer is expressing frustration, opting out,
    or asking to stop receiving messages.
    """
    msg_lower = message.lower().strip()

    hostile_keywords = [
        "stop",
        "spam",
        "useless",
        "unsubscribe",
        "dont message",
        "don't message",
        "leave me alone",
        "abuse",
        "fuck",
        "shit",
        "annoying",
        "not interested",
        "remove me",
        "delete my number",
        "stop messaging",
        "stop sending",
        "no more messages",
        "block",
        "irritating",
        "nonsense",
        "waste of time",
        "don't spam",
        "dont spam",
    ]

    for kw in hostile_keywords:
        if kw in msg_lower:
            return True

    return False


def detect_yes_intent(message: str) -> bool:
    """
    Identifies affirmative responses representing clear commitment or approval
    to move from pitches to actions.
    """
    msg_lower = message.lower().strip()

    # Highly affirmative multi-word commitment phrases
    commitment_phrases = [
        "lets do it",
        "let's do it",
        "let's go",
        "lets go",
        "go ahead",
        "do it",
        "send me",
        "send the",
        "send it",
        "proceed",
        "confirm slot",
        "confirm booking",
        "book slot",
        "book it",
        "yes please",
        "yes send",
        "haan kar do",
        "thik hai",
        "theek hai",
        "thik h",
        "done karo",
    ]

    for phrase in commitment_phrases:
        if phrase in msg_lower:
            return True

    # Single-word yes checks using regex to prevent false matches inside other words
    yes_patterns = [
        r"\byes\b",
        r"\bok\b",
        r"\bokay\b",
        r"\bsure\b",
        r"\bconfirm\b",
        r"\bdone\b",
        r"\bhaan\b",
        r"\bhan\b",
        r"\bkaro\b",
        r"\byup\b",
        r"\byeah\b",
        r"\bagree\b",
    ]

    for pattern in yes_patterns:
        if re.search(pattern, msg_lower):
            return True

    return False
