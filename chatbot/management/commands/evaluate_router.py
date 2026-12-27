import time

from django.core.management.base import BaseCommand, CommandError
from langchain_core.callbacks import get_usage_metadata_callback

from chatbot.assistant import create_llm, is_ai_enabled
from chatbot.chains import ROUTER_PROMPT, Classification, ask
from chatbot.phrases import MIN_CORRECT, PHRASES

MAX_FAILURES_IN_A_ROW = 3


class Command(BaseCommand):
    help = 'Mede o router com as 40 frases de teste. Faz 40 chamadas reais à OpenRouter.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--interval', type=float, default=3.5,
            help='Segundos entre chamadas. Modelos gratuitos aceitam 20 por minuto.',
        )

    def handle(self, *args, interval, **options):
        if not is_ai_enabled():
            raise CommandError(
                'IA desligada. Defina CHATBOT_AI_ENABLED=True, OPENROUTER_API_KEY '
                'e OPENROUTER_MODEL no .env.'
            )
        # An invalid answer or a failure is an error here, even where the chat would
        # treat it as out of scope, so that it never counts as a correct phrase.
        classifier = ask(create_llm(), ROUTER_PROMPT, Classification)
        cases = [(route, text) for route, texts in PHRASES.items() for text in texts]
        correct = failures_in_a_row = 0
        durations = []
        with get_usage_metadata_callback() as usage:
            for number, (expected, text) in enumerate(cases, start=1):
                started_at = time.monotonic()
                try:
                    result = classifier.invoke({'message': text})
                    route = result.route if result else 'resposta inválida'
                    failures_in_a_row = 0
                except Exception as error:
                    status = getattr(error, 'status_code', '')
                    route = f'falha {type(error).__name__} {status}'.strip()
                    failures_in_a_row += 1
                durations.append(time.monotonic() - started_at)

                if route == expected:
                    correct += 1
                else:
                    self.stdout.write(f'{text!r}: esperado {expected}, veio {route}')
                if failures_in_a_row == MAX_FAILURES_IN_A_ROW:
                    raise CommandError(
                        f'Parei após {MAX_FAILURES_IN_A_ROW} falhas seguidas: '
                        f'{correct} certas em {number} frases enviadas.'
                    )
                if number < len(cases):
                    time.sleep(max(0, interval - durations[-1]))

        self.stdout.write(
            f'Tempo por frase: média {sum(durations) / len(durations):.1f}s, '
            f'máximo {max(durations):.1f}s.'
        )
        self.stdout.write(f'Modelos usados: {", ".join(usage.usage_metadata) or "não informado"}.')
        summary = f'{correct} de {len(cases)} frases na rota certa (mínimo {MIN_CORRECT}).'
        if correct < MIN_CORRECT:
            raise CommandError(summary)
        self.stdout.write(self.style.SUCCESS(summary))
