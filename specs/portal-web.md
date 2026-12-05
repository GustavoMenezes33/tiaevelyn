# Portal web (Django + PostgreSQL)

## Visão geral

```
Navegador ──► Django (templates + HTMX) ──┐
                                          ├──► PostgreSQL
Telegram ──► bot TS ──► API REST (DRF) ───┘   (o Django é dono do schema)
```

- O portal fica em `web/`. Ele tem a interface (aluno e professor), a API usada pelo bot e o Django Admin.
- O bot passa a usar o portal quando `PORTAL_API_URL` está definido. Sem essa variável, o perfil e o vocabulário continuam no SQLite local, e não há trilha nem registro de atividades.
- O histórico das conversas continua no SQLite do bot, porque é só contexto do LLM.

## Apps e modelos

| App | Modelos |
|---|---|
| `accounts` | `StudentProfile` (1:1 com `User`; nível, origem do nível, erros, temas, objetivos, interesses, skill pendente, `telegram_user_id`) e `TelegramLinkCode` |
| `curriculum` | `CanDo` (meta do QECR), `TaskTemplate` (tarefa TBLT, ligada a uma skill e a um canal) e `QuizQuestion` |
| `progress` | `ActivityAttempt`, `CanDoStatus`, `LevelChange` e `VocabularyItem` (com campos do SM-2) |
| `api` | autenticação por token de serviço e endpoints do bot |

A regra de nível fica num lugar só, `progress/services.py`, e é usada pela API e pelas telas. As funções principais são `record_attempt`, `recompute_can_do`, `level_progress`, `change_level` e `sm2_review`.

## Perfis e controle de acesso

- **Aluno** (grupo `aluno`): vê só os próprios dados. As views filtram sempre por `request.user`, e o acesso a dados de outro aluno retorna 404.
- **Professor** (grupo `professor`, ou superusuário): lista de alunos, detalhe de cada um, mudança de nível com motivo, edição de objetivos e interesses, cadastro de alunos e Django Admin.
- **Aluno provisório:** quando alguém fala com o bot antes de ter conta, o portal cria um usuário `tg_<id>` sem senha. Ao usar `/vincular`, o histórico dele é transferido para a conta real e o provisório é apagado.

## API (`/api/v1/`)

O bot se autentica com o cabeçalho `Authorization: Bearer <BOT_API_TOKEN>`. Sem token, ou com token errado, a resposta é 401.

| Método e rota | Uso |
|---|---|
| `GET/PATCH students/{tg_id}/profile` | ler ou atualizar o perfil (formato camelCase, igual ao `StudentProfile` do bot) |
| `GET students/{tg_id}/vocabulary?limit=N` | `count`, `recentTerms` e `dueCount` |
| `POST students/{tg_id}/vocabulary` | `{items:[{term, meaning, example?}], source}`, que retorna `{added, count}` |
| `POST students/{tg_id}/attempts` | `{skill, score, canDo?, isLevelTest?, summary?}`, que retorna o status da meta, a promoção (se houve) e o progresso |
| `GET students/{tg_id}/progress` | nível, %, metas pendentes, se a avaliação está liberada e os códigos válidos |
| `POST link` | `{code, telegramUserId}`, a partir do código de 6 dígitos gerado na tela "Telegram" (válido por 15 min) |

## Integração no bot

- `src/api/PortalClient.ts`: cliente HTTP com timeout de 10 s e até 2 novas tentativas em erros 502, 503 e 504.
- `src/memory/StudentStore.ts`: interface assíncrona com duas implementações, `SqliteStudentStore` e `PortalStudentStore`. A escolha é feita em `src/main.ts`.
- Ferramenta `registrar_atividade` (`src/tools/RegisterActivityTool.ts`): só é oferecida ao LLM quando o portal está configurado.
- `SystemPromptBuilder` acrescenta ao prompt a trilha (metas pendentes, códigos válidos e se a avaliação está liberada).
- Comandos: `/vincular <código>`. O `/nivel` agora também mostra o progresso na trilha.
