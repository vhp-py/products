import json
import time
from unittest import mock

from django.core.cache import cache
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from chatbot import chains
from chatbot.keywords import answer_by_keywords
from chatbot.limits import MAX_MESSAGES, WINDOW_MINUTES
from chatbot.views import INVALID_REPLY, LIMIT_REPLY, MAX_MESSAGE_LENGTH

JACKET_REPLY = chains.CUSTOMIZATION_REPLY.format(piece='sua jaqueta')
WHATSAPP_NUMBER = '5511999998888'


@override_settings(
    CHATBOT_AI_ENABLED=False,
    WHATSAPP_NUMBER=WHATSAPP_NUMBER,
    CACHES={
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'chat-tests',
        }
    },
)
class ChatTests(TestCase):
    def setUp(self):
        cache.clear()

    def send(self, message='Quero uma jaqueta', client=None, **extra):
        return (client or self.client).post(
            '/chat/', {'message': message}, content_type='application/json', **extra
        )

    def assertReply(self, response, status, reply):
        self.assertEqual(response.status_code, status)
        self.assertEqual(
            response.json(),
            {
                'reply': reply,
                'links': [],
                'whatsapp_url': f'https://wa.me/{WHATSAPP_NUMBER}',
            },
        )

    def test_visitor_receives_whatsapp_link(self):
        self.assertReply(self.send(), 200, JACKET_REPLY)

    def test_only_accepts_post(self):
        self.assertEqual(self.client.get('/chat/').status_code, 405)

    def test_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(self.send(client=client).status_code, 403)

        client.get('/')
        token = client.cookies['csrftoken'].value
        response = self.send(client=client, headers={'X-CSRFToken': token})
        self.assertReply(response, 200, JACKET_REPLY)

    def test_message_length_limit(self):
        self.assertReply(
            self.send('a' * MAX_MESSAGE_LENGTH), 200, chains.OUT_OF_SCOPE_REPLY
        )
        self.assertReply(self.send('a' * (MAX_MESSAGE_LENGTH + 1)), 400, INVALID_REPLY)

    def test_rejects_invalid_messages(self):
        bodies = ['', 'not json', '[]', '{}', '[' * 100_000, b'\xff']
        bodies += [json.dumps({'message': value}) for value in ('', '   ', None, 5)]
        for body in bodies:
            with self.subTest(body=body[:20]):
                response = self.client.post('/chat/', body, content_type='application/json')
                self.assertReply(response, 400, INVALID_REPLY)

    def test_limits_messages_per_visitor(self):
        for _ in range(MAX_MESSAGES):
            self.assertEqual(self.send().status_code, 200)
        self.assertReply(self.send(), 429, LIMIT_REPLY)
        # A new browser at the same address shares the limit; another address does not
        self.assertEqual(self.send(client=Client()).status_code, 429)
        self.assertEqual(self.send(REMOTE_ADDR='10.0.0.2').status_code, 200)

    def test_limit_ends_after_window(self):
        for _ in range(MAX_MESSAGES + 1):
            response = self.send()
        self.assertEqual(response.status_code, 429)
        later = time.time() + WINDOW_MINUTES * 60 + 1
        with mock.patch('django.core.cache.backends.locmem.time.time', return_value=later):
            self.assertEqual(self.send().status_code, 200)

    def test_public_pages_have_closed_chat(self):
        for name in ('home', 'galeria', 'sobre'):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertContains(response, 'class="chat-bolinha"', count=1)
                self.assertContains(response, 'aria-expanded="false"')
                self.assertContains(response, f'maxlength="{MAX_MESSAGE_LENGTH}"')


class KeywordTests(SimpleTestCase):
    sections = [
        {'code': code, 'title': title, 'description': '', 'url': f'/galeria/#{code}'}
        for code, title in (('jaquetas', 'Jaquetas'), ('decoracao', 'Decoração'))
    ]

    def test_names_the_piece(self):
        for message, expected in (
            ('Quero uma JAQUETA nova', 'sua jaqueta'),
            ('meu chapéu ficaria bem com spikes', 'seu chapéu'),
            ('Dá pra pintar minhas calças?', 'suas calças'),
            ('Quero uma camiseta com a foto do meu gato', 'sua camiseta'),
            ('Quero mudar meu tênis', 'seu tênis'),
            ('Tenho uma ideia', 'sua peça'),
        ):
            with self.subTest(message=message):
                route, answer = answer_by_keywords(message, [])
                self.assertEqual(route, 'customizacao')
                self.assertEqual(
                    answer['reply'], chains.CUSTOMIZATION_REPLY.format(piece=expected)
                )

    def test_portfolio_links(self):
        for message, codes in (
            ('Tem fotos de decoração?', ['decoracao']),
            ('Quero ver uma jaqueta', ['jaquetas']),
            ('Me mostra as jaquetas que ela fez', ['jaquetas']),
            ('Quero ver os trabalhos', ['jaquetas', 'decoracao']),
        ):
            with self.subTest(message=message):
                _, answer = answer_by_keywords(message, self.sections)
                self.assertEqual(
                    [link['url'] for link in answer['links']],
                    [f'/galeria/#{code}' for code in codes],
                )
        # Short words such as "de" are not enough to choose a work
        works = [*self.sections, {'code': 'corvo', 'title': 'Crânio de Corvo', 'url': '/'}]
        _, answer = answer_by_keywords('Tem fotos de decoração?', works)
        self.assertEqual([link['text'] for link in answer['links']], ['Decoração'])

        _, answer = answer_by_keywords('Quero ver os trabalhos', [])
        self.assertEqual(answer, {'reply': chains.EMPTY_PORTFOLIO_REPLY, 'links': []})

    def test_fixed_routes(self):
        for message, reply in (
            ('Quanto custa uma jaqueta?', chains.HOW_IT_WORKS_REPLY),
            ('Qual o prazo?', chains.HOW_IT_WORKS_REPLY),
            ('Oi', chains.OUT_OF_SCOPE_REPLY),
            ('Qual é a capital da França?', chains.OUT_OF_SCOPE_REPLY),
        ):
            with self.subTest(message=message):
                self.assertEqual(answer_by_keywords(message, [])[1]['reply'], reply)
