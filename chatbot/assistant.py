import logging
import time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

from django.conf import settings
from django.urls import reverse
from langchain_openrouter import ChatOpenRouter
from openrouter.utils import RetryConfig

from chatbot.chains import build_chain
from chatbot.keywords import answer_by_keywords
from chatbot.limits import register_ai_message
from products.models import Product, Section

TIMEOUT_SECONDS = 15
MAX_OUTPUT_TOKENS = 1000
MAX_MODELS = 3  # Accepted by OpenRouter in one request

logger = logging.getLogger(__name__)
executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix='chat')


def is_ai_enabled():
    return bool(
        settings.CHATBOT_AI_ENABLED
        and settings.OPENROUTER_API_KEY
        and settings.OPENROUTER_MODELS
    )


def create_llm():
    models = settings.OPENROUTER_MODELS[:MAX_MODELS]
    return ChatOpenRouter(
        model=models[0],
        api_key=settings.OPENROUTER_API_KEY,
        timeout=TIMEOUT_SECONDS * 1000,
        max_tokens=MAX_OUTPUT_TOKENS,
        # max_retries=0 is not enough: the SDK would retry server errors for up to 1 hour
        max_retries=0,
        model_kwargs={
            'retries': RetryConfig('none', None, False),
            # OpenRouter tries the next model when one is busy or unavailable
            'models': models,
        },
        openrouter_provider={
            # Most free models require it: providers may keep and train on the messages
            'data_collection': 'allow',
            'require_parameters': True,
            # As text: with numbers, the SDK silently drops all these preferences
            'max_price': {'prompt': '0', 'completion': '0'},
        },
        app_url=None,
        app_title=None,
    )


@lru_cache(maxsize=1)
def get_chain():
    return build_chain(create_llm())


def published_works():
    """Visible sections, then the pieces with photo that none of them shows."""
    visible = Section.objects.visible()
    sections = [
        {
            'code': section.slug,
            'title': section.title,
            'description': section.description,
            'url': section.get_absolute_url(),
        }
        for section in visible
    ]
    pieces = Product.objects.exclude(sectionimage__section__in=visible).order_by('-pk')
    return sections + [
        {
            'code': f'peca-{piece.pk}',
            'title': piece.name,
            'description': piece.description,
            'url': reverse('detalhe_produto', args=[piece.pk]),
        }
        for piece in pieces if piece.has_photo
    ]


def ask_ai(message, works):
    """Return the chain result, or None when the AI is unavailable."""
    if not is_ai_enabled():
        return None
    if not register_ai_message():
        logger.warning('chat fallback: daily limit reached')
        return None

    started_at = time.monotonic()
    # The HTTP timeout restarts on every read; the future bounds the whole answer.
    future = executor.submit(
        lambda data: get_chain().invoke(data), {'message': message, 'works': works}
    )
    try:
        result = future.result(timeout=TIMEOUT_SECONDS)
    except Exception as error:
        future.cancel()
        # The error text may quote the visitor's message, so log only its type
        logger.warning(
            'chat fallback: %s after %.1fs',
            type(error).__name__, time.monotonic() - started_at,
        )
        return None
    logger.info(
        'chat route=%s duration=%.1fs', result['route'], time.monotonic() - started_at
    )
    return result


def answer_message(message):
    """Answer with the AI, or by keywords when it is unavailable."""
    works = published_works()
    result = ask_ai(message, works)
    if result:
        return result['answer']
    route, answer = answer_by_keywords(message, works)
    logger.info('chat route=%s by keywords', route)
    return answer
