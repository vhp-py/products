from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

MAX_MESSAGES = 10
WINDOW_MINUTES = 10
DAY_SECONDS = 24 * 60 * 60


def count_within(key, maximum, seconds):
    """Count one use of the key and tell whether it is still within the maximum."""
    cache.add(key, 0, timeout=seconds)
    try:
        return cache.incr(key) <= maximum
    except ValueError:  # The window ended between the two cache calls
        return count_within(key, maximum, seconds)


def register_message(visitor):
    return count_within(f'chat-messages:{visitor}', MAX_MESSAGES, WINDOW_MINUTES * 60)


def register_ai_message():
    """Site-wide daily limit, because each AI message has a cost."""
    key = f'chat-ai-messages:{timezone.localdate()}'
    return count_within(key, settings.CHATBOT_DAILY_LIMIT, DAY_SECONDS)
