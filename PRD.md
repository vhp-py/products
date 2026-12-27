# PRD: Portfólio Milla Customizações com chatbot

**Data:** 26/12/2026
**Status:** rascunho para revisão, nada implementado

## 1. Contexto e objetivo

A Milla Customizações faz peças sob encomenda. O site atual parece uma loja: mostra preço, usa cartões de produto e fala em "encomendar" um item pronto.

O objetivo é transformá-lo em um **portfólio**, que mostra trabalhos já feitos e leva o visitante a contar sua ideia pelo WhatsApp.

O site terá sucesso quando:

- o visitante entender que as peças são exemplos feitos sob encomenda, e não estoque;
- a Milla conseguir publicar fotos sozinha, pelo admin;
- o chat levar o interessado ao WhatsApp em uma única resposta.

## 2. Quem usa

| Pessoa | O que precisa |
|---|---|
| Visitante | Ver os trabalhos, entender como funciona e falar com a Milla |
| Milla (admin) | Criar seções, subir fotos e escolher a ordem em que aparecem |

## 3. Escopo

| Feature | Prioridade |
|---|---|
| F1. De loja para portfólio | Alta |
| F2. Remoção das miniaturas | Alta |
| F3. Seções de imagens com carrossel | Alta |
| F4. Chatbot flutuante | Alta, depois de F1 a F3 |

**Fora do escopo:** carrinho, pagamento, estoque, cadastro de clientes, envio de fotos pelo chat, atendimento automático dentro do WhatsApp e histórico de conversas salvo no banco.

## 4. Features

### F1. De loja para portfólio

- Remover o preço das páginas públicas e da mensagem do WhatsApp. O campo continua no banco, mas deixa de ser obrigatório.
- Trocar textos de venda por textos de portfólio. Exemplo: "Gostaria de encomendar a relíquia" vira "Vi esta peça no portfólio e quero algo nesse estilo".
- Informar, na home e na página da peça, que os trabalhos são feitos sob encomenda.
- Usar "Quero uma peça assim" como botão principal, com link para o WhatsApp.
- Manter a identidade visual gótica atual.

**Critérios de aceite**

- [ ] Nenhuma página pública mostra preço.
- [ ] Home e página da peça informam que o trabalho é sob encomenda.
- [ ] O link do WhatsApp abre a conversa certa, com o código do país (55), que falta hoje.
- [ ] As URLs atuais das peças continuam funcionando.

### F2. Remoção das miniaturas

**Interpretação adotada:** "miniaturas" são as fotos pequenas dos cartões da galeria, cortadas em 250 px de altura e com filtro acinzentado.

- Remover a grade de cartões com fotos pequenas.
- Mostrar as fotos grandes nos carrosséis da F3, sem corte e com as cores originais.
- Não usar uma faixa de miniaturas como navegação do carrossel.

**Critérios de aceite**

- [ ] A galeria não tem mais cartões com fotos reduzidas.
- [ ] Fotos verticais e horizontais aparecem inteiras, sem distorção.

### F3. Seções de imagens com carrossel

A galeria passa a ser formada por seções, como "Jaquetas" ou "Decoração". Cada seção tem um carrossel próprio.

**No admin, a Milla pode:**

- criar, editar, ordenar, publicar e ocultar seções;
- enviar várias fotos de uma vez para uma seção;
- definir legenda, texto alternativo e ordem de cada foto;
- ligar uma foto a uma peça já cadastrada, se quiser.

**No site, o visitante pode:**

- navegar por setas, teclado ou deslizando o dedo;
- ver a posição atual, como "2 de 8";
- ir direto a uma seção por um menu, que substitui o filtro de categorias.

**Regras**

- Seção oculta ou sem fotos não aparece no site.
- Seção com uma única foto não mostra setas.
- O carrossel não avança sozinho.
- São aceitos JPEG, PNG e WebP de até 10 MB por foto. O servidor verifica o conteúdo do arquivo, não só a extensão.
- O servidor gera uma versão otimizada para a web e remove metadados da foto, como a localização.

**Modelo de dados proposto**

| Modelo | Campos |
|---|---|
| `Secao` | título, slug, descrição, ordem, publicada |
| `ImagemSecao` | seção, imagem, legenda, texto alternativo, ordem, peça (opcional) |

`Category` e `Product` continuam existindo. As duas peças atuais só aparecem na nova galeria depois que suas fotos forem ligadas a uma seção.

**Critérios de aceite**

- [ ] A Milla cria uma seção e envia 5 fotos de uma vez, sem mexer em código.
- [ ] A ordem definida no admin é a mesma exibida no site.
- [ ] O carrossel funciona no celular, no computador e só com o teclado.
- [ ] Arquivo inválido ou grande demais é recusado com mensagem clara.

### F4. Chatbot flutuante

#### Experiência

- Uma bolinha flutuante aparece em todas as páginas públicas, sem cobrir o botão "Sobre".
- O chat **só abre quando a pessoa clica**. Nada abre sozinho e nenhuma chamada à IA acontece antes da primeira mensagem.
- A pessoa pode fechar o chat a qualquer momento. A conversa fica na tela até ela sair da página.
- Enquanto a resposta não chega, o chat mostra que está respondendo.
- Um aviso curto informa que as respostas são automáticas e pede para não enviar dados pessoais.

#### Conversa de referência

> **Visitante:** Quero uma jaqueta customizada
>
> **Chat:** Bem-vindo(a) à Milla Customizações! Pegamos sua jaqueta e customizamos do jeito que você quer. É só entrar em contato comigo e dizer a sua ideia: [link do WhatsApp]

O texto original dizia "à loja Milla Customizações". A palavra "loja" saiu para combinar com a ideia de portfólio.

#### Funcionamento

```text
Mensagem → validação e limite de uso → router (classifica) → chain da rota → resposta
```

O router só classifica a mensagem. Cada rota tem sua própria chain, com prompt e testes separados.

| Rota | Quando usar | O que a chain faz |
|---|---|---|
| `customizacao` | Quer uma peça ou tem uma ideia | Identifica a peça e preenche o texto de referência com o link do WhatsApp |
| `portfolio` | Quer ver trabalhos | Indica seções publicadas, com link, sem inventar nenhuma |
| `como_funciona` | Pergunta sobre processo, prazo ou preço | Responde com informações aprovadas pela Milla. Prazo e valor são sempre combinados pelo WhatsApp |
| `fora_do_escopo` | Qualquer outro assunto | Explica com gentileza o que o chat faz e oferece o WhatsApp |

**Regras**

- Classificação incerta ou inválida vai para `fora_do_escopo`.
- Se a peça não for identificada, o chat diz "sua peça". O texto concorda com o gênero: "sua jaqueta", "seu vestido".
- O link do WhatsApp é montado pelo servidor, nunca pela IA.
- O chat não promete preço, prazo nem disponibilidade.
- Na primeira versão, cada mensagem é tratada sozinha, sem memória das anteriores.
- Se a IA falhar ou demorar mais de 15 segundos, o chat mostra uma mensagem fixa com o link do WhatsApp.

#### Proposta técnica

- Novo app Django `chatbot`, separado de `products`.
- Endpoint `POST /chat/`, com proteção CSRF e resposta em JSON.
- LangChain com o pacote `langchain-openrouter` (`ChatOpenRouter`).
- Classificação com saída estruturada, limitada às quatro rotas, e `RunnableLambda` para escolher a chain.
- Modelo definido por variável de ambiente, para trocar sem mudar o código. Ele precisa aceitar saída estruturada.

| Variável | Uso |
|---|---|
| `OPENROUTER_API_KEY` | Chave da OpenRouter, somente no servidor |
| `OPENROUTER_MODEL` | Modelo usado pelo chat |
| `WHATSAPP_NUMBER` | Número com código do país, usado no site todo |

#### Segurança, privacidade e custo

- A chave nunca vai para o navegador nem para o Git.
- Cada mensagem tem no máximo 500 caracteres.
- Limite inicial de 10 mensagens a cada 10 minutos por visitante, além de um teto diário para o site.
- A resposta é exibida como texto, sem interpretar HTML. As chains não têm acesso ao admin nem a dados privados.
- Os logs guardam rota, duração e erros, mas não o conteúdo das mensagens.
- A chave da OpenRouter terá um limite de gasto.

**Modelo gratuito ou pago:** os modelos gratuitos da OpenRouter permitem 20 chamadas por minuto e 50 por dia, ou 1.000 por dia para contas que já compraram ao menos US$ 10 em créditos. Cada mensagem pode usar duas chamadas, uma do router e outra da chain. Assim, 50 chamadas atendem cerca de 25 mensagens por dia. A recomendação é testar com um modelo gratuito e publicar com um modelo pago de baixo custo.

**Critérios de aceite**

- [ ] O chat só abre com clique e funciona no celular e com teclado.
- [ ] "Quero uma jaqueta customizada" gera a resposta de referência, com o link correto.
- [ ] Em um conjunto de 40 frases de teste, 10 por rota, pelo menos 36 vão para a rota certa.
- [ ] Pedidos para ignorar as instruções não mudam o link nem revelam o prompt.
- [ ] Com a OpenRouter fora do ar, o visitante ainda recebe o link do WhatsApp.
- [ ] Ao passar do limite de uso, o visitante recebe um aviso claro e o link do WhatsApp.
- [ ] Os testes automatizados rodam sem chamar a OpenRouter.

## 5. Requisitos gerais

- Interface em português e adaptada a celulares.
- Contraste legível, textos alternativos e navegação por teclado.
- Fotos carregadas aos poucos, conforme a pessoa rola a página.
- Testes automatizados para páginas, envio de fotos e rotas do chat.

## 6. Dependências e ordem de entrega

1. **Fase 1 do diagnóstico de segurança.** Ela cria o `.env`, necessário para guardar a chave da OpenRouter, e atualiza o Pillow, que processa as fotos. Ainda aguarda aprovação.
2. **F1 e F2:** textos, remoção de preços e das miniaturas.
3. **F3:** seções, envio de fotos e carrosséis.
4. **F4:** chatbot, que usa as seções da F3 para indicar trabalhos.

Antes de publicar, também é preciso definir a hospedagem e onde as fotos ficarão guardadas.

## 7. Riscos

| Risco | Como reduzir |
|---|---|
| Uso abusivo do chat gerar custo | Limite por visitante, teto diário e limite de gasto na chave |
| A IA inventar informações | Texto de referência fixo, informações aprovadas e link montado pelo servidor |
| Modelo sair do ar ou mudar | Modelo configurável e mensagem fixa de reserva |
| Mensagens serem registradas por provedores de IA | Aviso no chat e escolha de provedores que não guardem os dados |
| Fotos pesadas deixarem o site lento | Limite de tamanho e versão otimizada |

## 8. Perguntas em aberto

1. "Miniaturas" são mesmo as fotos pequenas dos cartões da galeria?
2. O preço deve sumir por completo, como proposto, ou virar "a partir de"?
3. Quais serão as primeiras seções?
4. O que o chat pode dizer sobre prazo, envio e formas de pagamento?
5. A pessoa sempre envia a própria peça, ou a Milla também fornece a peça base?

## 9. Referências

- [ChatOpenRouter na documentação do LangChain](https://docs.langchain.com/oss/python/integrations/chat/openrouter)
- [Roteamento entre chains no LangChain](https://python.langchain.com/docs/how_to/routing)
- [Saídas estruturadas na OpenRouter](https://openrouter.ai/docs/structured-outputs)
- [Limites de uso da OpenRouter](https://openrouter.ai/docs/api_reference/limits)
