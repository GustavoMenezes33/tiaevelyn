# TiaEvelyn 👩‍🏫

Agente de IA que atua como professora de inglês no **Telegram**. Ela corrige textos, propõe exercícios, conversa por voz e lembra do nível e dos erros de cada aluno. Um **portal web** opcional mostra a evolução do aluno em uma trilha do A1 ao C2.

| Parte | Tecnologia | Pasta |
|---|---|---|
| Bot | Node.js, TypeScript, grammY, SQLite | [`src/`](src/) |
| Skills da professora | Markdown | [`.agents/skills/`](.agents/skills/) |
| Portal e API (opcional) | Django, HTMX, PostgreSQL | [`web/`](web/) |

## Requisitos

- Node.js 20+
- Um bot do Telegram, criado no [@BotFather](https://t.me/BotFather), e o seu ID numérico ([@userinfobot](https://t.me/userinfobot))
- Chave de API de um LLM: Gemini, DeepSeek, Groq ou Anthropic
- Para o portal: Python 3.12 e Docker
- Para áudio: `ffmpeg`, [Whisper](https://github.com/openai/whisper) (`pip install openai-whisper`) e `edge-tts` (`pip install -U edge-tts`)

## Rodar o bot

```bash
npm install
cp .env.example .env
npm run dev
```

No `.env`, preencha `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USER_IDS`, `LLM_PROVIDER` e a chave do provedor escolhido. As demais opções estão comentadas no [`.env.example`](.env.example).

Só os IDs em `TELEGRAM_ALLOWED_USER_IDS` são atendidos.

## Rodar o portal (opcional)

No Linux e no macOS, troque `.venv/Scripts/` por `.venv/bin/`.

```bash
docker compose up -d --wait
cd web
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
cp .env.example .env                              # defina DJANGO_SECRET_KEY e BOT_API_TOKEN
.venv/Scripts/python manage.py migrate
.venv/Scripts/python manage.py seed_curriculum    # metas, tarefas e quizzes
.venv/Scripts/python manage.py createsuperuser    # conta de professor
.venv/Scripts/python manage.py runserver
```

O portal abre em http://127.0.0.1:8000.

### Ligar o bot ao portal

1. No `.env` da raiz, defina `PORTAL_API_URL=http://127.0.0.1:8000/api/v1` e o mesmo `BOT_API_TOKEN` de `web/.env`. Reinicie o bot.
2. No portal, entre como professor e crie o aluno em **Alunos → Novo aluno**.
3. O aluno entra no portal, gera um código em **Telegram** e envia `/vincular <código>` ao bot.

Com essa ligação, o bot precisa do portal no ar para responder. Sem `PORTAL_API_URL`, ele funciona sozinho e guarda tudo no SQLite local.

## Comandos do bot

| Comando | O que faz |
|---|---|
| `/nivelamento` | aplica um teste de nível |
| `/nivel` | mostra o perfil; `/nivel B1` define o nível |
| `/vincular 123456` | liga o Telegram à conta do portal |
| `/nova` | começa uma conversa nova |
| `/ajuda` | mostra a ajuda |

## Criar uma skill

Crie `.agents/skills/<nome>/SKILL.md`. O bot carrega a skill sem reiniciar.

```markdown
---
name: minha-skill
description: Quando usar esta skill (é o que o roteador lê para decidir).
expects_reply: true   # opcional: a skill termina com perguntas ao aluno
---

Instruções para a professora.
```

## Testes

```bash
npm run typecheck                               # bot
cd web && .venv/Scripts/python manage.py test   # portal
```

## Problemas comuns

- **A resposta em áudio falha com HTTP 403:** use `TTS_ENGINE=cli` no `.env` e atualize o `edge-tts` (7.3.1 ou mais novo).
- **O Django trava ao iniciar:** o PostgreSQL não está no ar. Confira com `docker compose ps`.

## Documentação

[Arquitetura](specs/architecture.md) · [Portal e API](specs/portal-web.md) · [Metodologia de ensino](specs/metodologia.md) · [Todas as specs](specs/)
