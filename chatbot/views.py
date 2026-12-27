import json

from django.http import JsonResponse
from django.views.decorators.http import require_POST

from app.context_processors import whatsapp
from chatbot.assistant import answer_message
from chatbot.limits import MAX_MESSAGES, WINDOW_MINUTES, register_message

MAX_MESSAGE_LENGTH = 500

INVALID_REPLY = f'Escreva uma mensagem de 1 a {MAX_MESSAGE_LENGTH} caracteres.'
LIMIT_REPLY = (
    f'O limite é de {MAX_MESSAGES} mensagens a cada {WINDOW_MINUTES} minutos. '
    'Espere um pouco ou fale direto pelo WhatsApp.'
)


def read_message(body):
    """Return the visitor's message, or None when it is missing or invalid."""
    try:
        message = json.loads(body)['message'].strip()
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return None
    return message if 0 < len(message) <= MAX_MESSAGE_LENGTH else None


@require_POST
def chat(request):
    def respond(reply, links=(), status=200):
        data = {'reply': reply, 'links': links, **whatsapp(request)}
        return JsonResponse(data, status=status)

    message = read_message(request.body)
    if message is None:
        return respond(INVALID_REPLY, status=400)
    if not register_message(request.META['REMOTE_ADDR']):
        return respond(LIMIT_REPLY, status=429)
    return respond(**answer_message(message))
