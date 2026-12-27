const RESPONSE_TIMEOUT_MS = 20000;
const FAILURE_REPLY = 'O chat não conseguiu responder agora. Fale direto com a Milla pelo WhatsApp.';

const chat = document.querySelector('.chat');
const bubble = chat.querySelector('.chat-bolinha');
const panel = chat.querySelector('.chat-painel');
const messages = chat.querySelector('.chat-mensagens');
const form = chat.querySelector('.chat-formulario');
const input = form.elements.message;
const sendButton = form.querySelector('button');

const setOpen = (open) => {
    panel.hidden = !open;
    bubble.setAttribute('aria-expanded', open);
    (open ? input : bubble).focus();
};

// Texts go in as plain text, so HTML in a message is never interpreted.
const addMessage = (text, className = '') => {
    const message = document.createElement('p');
    message.className = `chat-mensagem ${className}`;
    message.textContent = text;
    messages.append(message);
    messages.scrollTop = messages.scrollHeight;
    return message;
};

const createLink = (text, url) => {
    const link = document.createElement('a');
    link.href = url;
    link.textContent = text;
    return link;
};

const addReply = ({ reply, links, whatsapp_url: whatsappUrl }) => {
    const whatsappLink = createLink('Chamar no WhatsApp', whatsappUrl);
    whatsappLink.target = '_blank';
    whatsappLink.rel = 'noopener';
    addMessage(reply).append(...links.map(({ text, url }) => createLink(text, url)), whatsappLink);
    messages.scrollTop = messages.scrollHeight;
};

const askServer = async (message) => {
    const response = await fetch(chat.dataset.url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': form.elements.csrfmiddlewaretoken.value,
        },
        body: JSON.stringify({ message }),
        signal: AbortSignal.timeout(RESPONSE_TIMEOUT_MS),
    });
    // Refused messages also come as JSON; anything else is a failure.
    return response.json();
};

bubble.addEventListener('click', () => setOpen(panel.hidden));
chat.querySelector('.chat-fechar').addEventListener('click', () => setOpen(false));
panel.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') setOpen(false);
});

form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const message = input.value.trim();
    if (!message) return;

    addMessage(message, 'chat-visitante');
    input.value = '';
    input.focus();
    sendButton.disabled = true;
    const pending = addMessage('Respondendo...', 'chat-respondendo');

    let answer;
    try {
        answer = await askServer(message);
    } catch {
        answer = { reply: FAILURE_REPLY, links: [], whatsapp_url: chat.dataset.whatsappUrl };
    }

    pending.remove();
    addReply(answer);
    sendButton.disabled = false;
});

chat.hidden = false;
