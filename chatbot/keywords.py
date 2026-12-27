"""Answers chosen by keywords, for when the AI is off, over its limit or failing."""

import re
import unicodedata

from chatbot.chains import (
    HOW_IT_WORKS_REPLY,
    OUT_OF_SCOPE,
    OUT_OF_SCOPE_REPLY,
    Piece,
    WorkChoice,
    customization_answer,
    portfolio_answer,
)

# All words are lowercase and without accents, like the result of `normalize`
HOW_IT_WORKS = set(
    'quanto custa custo preco valor orcamento prazo demora entrega entregam envia enviam '
    'envio frete mandar mando correio pix cartao boleto pagar pagamento parcela parcelar '
    'funciona processo etapa'.split()
)
PORTFOLIO = set('ver mostra mostrar galeria portfolio exemplo trabalho'.split())
PHOTOS = {'foto', 'imagem', 'imagens'}
WISHES = set('quero queria gostaria preciso tenho encomendar'.split())
CUSTOMIZATION = set(
    'customizar customizado customizada customizacao personalizar personalizado '
    'personalizada pintar bordar encomendar encomenda ideia peca'.split()
)
PIECES = {
    'seu': set(
        'vestido colete moletom casaco sobretudo short shorts corset espartilho bone '
        'chapeu gorro cinto lenco tenis sapato coturno colar brinco quadro espelho '
        'candelabro castical vaso abajur'.split()
    ),
    'sua': set(
        'jaqueta camiseta camisa calca saia blusa regata bolsa mochila carteira bota '
        'sandalia bandana luva meia capa touca pulseira gargantilha mascara caixa caneca '
        'moldura almofada luminaria'.split()
    ),
}


def normalize(word):
    decomposed = unicodedata.normalize('NFKD', word.casefold())
    return ''.join(char for char in decomposed if not unicodedata.combining(char))


def read_words(text):
    """Words as written, by their normalized form and by its singular in -s."""
    words = {}
    for word in re.findall(r'\w+', text):
        normalized = normalize(word)
        words[normalized] = word
        words.setdefault(normalized.removesuffix('s'), word)
    return words


def find_route(words):
    found = words.keys()
    if found & HOW_IT_WORKS:
        return 'como_funciona'
    # "Quero uma camiseta com a foto do meu gato" is a piece, not a request for photos
    if found & PORTFOLIO or (found & PHOTOS and not found & WISHES):
        return 'portfolio'
    if found & CUSTOMIZATION or find_piece(words):
        return 'customizacao'
    return OUT_OF_SCOPE


def find_piece(words):
    for name, written in words.items():
        for possessive, pieces in PIECES.items():
            if name in pieces:
                is_plural = normalize(written) != name
                return Piece(name=written, possessive=possessive + 's' * is_plural)
    return None


def answer_by_keywords(message, works):
    """Return the route and the answer, always with the server's own texts."""
    words = read_words(message)
    route = find_route(words)
    if route == 'customizacao':
        answer = customization_answer({'message': message, 'piece': find_piece(words)})
    elif route == 'portfolio':
        codes = [
            work['code'] for work in works
            if any(len(word) > 3 for word in words.keys() & read_words(work['title']).keys())
        ]
        answer = portfolio_answer({'works': works, 'choice': WorkChoice(codes=codes)})
    else:
        reply = HOW_IT_WORKS_REPLY if route == 'como_funciona' else OUT_OF_SCOPE_REPLY
        answer = {'reply': reply, 'links': []}
    return route, answer
