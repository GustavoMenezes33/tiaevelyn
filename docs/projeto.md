# TiaEvelyn: uma professora de inglês em forma de agente de IA

**Aluno:** Luís Gustavo Oliveira Menezes  
**Curso:** Pós-Graduação em Sistemas e Agentes Inteligentes, Universidade Federal de Goiás (UFG)  
**Disciplina:** ePrompt | **Professor:** Sandeco | **Turma:** T4  

**Vídeo:** https://youtu.be/oW92sI7qGjk  
**Repositório:** https://github.com/GustavoMenezes33/tiaevelyn  

---

## 1. Resumo

A TiaEvelyn é um agente de IA que faz o papel de uma professora de inglês. O aluno conversa com ela pelo Telegram, por texto, voz ou documentos, e acompanha a própria evolução em um portal web.

O projeto tem dois diferenciais em relação a um chatbot comum:

1. **Memória pedagógica.** A professora lembra o nível, os erros frequentes, os temas estudados, os objetivos e os interesses de cada aluno, e usa isso em toda resposta.
2. **Progresso com critério.** Cada atividade corrigida vira uma evidência em uma trilha de 54 metas, do A1 ao C2, baseada no Quadro Europeu Comum de Referência (QECR).

## 2. Problema e proposta

Quem estuda inglês sozinho tem conteúdo de sobra. O que falta é acompanhamento: alguém que saiba em que nível o aluno está, quais erros ele repete, o que já estudou e o que deve praticar a seguir. Em um chat de IA de uso geral, o aluno precisa dar esse contexto e conduzir o próprio estudo.

**Objetivo geral:** oferecer um acompanhamento contínuo e personalizado a quem estuda inglês, em um canal que a pessoa já usa todos os dias.

**Objetivos específicos:**

- corrigir e propor atividades adequadas ao nível do aluno;
- manter um perfil persistente, que se atualiza com o uso;
- definir com clareza o que falta para subir de nível;
- dar ao professor humano uma visão de todos os alunos;
- permitir criar ou ajustar o comportamento da professora sem programar.

## 3. Evolução do projeto

| Etapa | Entrega |
|---|---|
| **1. O agente** | Bot do Telegram com ciclo ReAct, skills, memória em SQLite, voz e vários LLMs |
| **2. O portal** | Portal web em Django com PostgreSQL, trilha de níveis, quizzes, revisão de vocabulário, área do professor e API que liga o bot ao portal |

A primeira etapa seguiu as specs do SandeClaw (pasta `specs/`), adaptadas para o ensino de inglês: primeiro a especificação, depois o código. A segunda ganhou specs próprias, `metodologia.md` e `portal-web.md`.

## 4. O que o sistema faz

### 4.1 No Telegram

- Recebe texto, documentos (PDF e MD) e mensagens de voz, transcritas localmente pelo Whisper.
- Responde em texto, em arquivo `.md` ou em áudio.
- Corrige textos, explica gramática, propõe leituras, ensina vocabulário, monta aulas e faz role-play.
- Aplica teste de nivelamento e, quando a trilha permite, a avaliação para subir de nível.
- Nas respostas em áudio, adapta o idioma: em A1 e A2, inglês simples com uma frase de apoio em português; a partir do B1, só inglês.

| Comando | Função |
|---|---|
| `/nivelamento` | teste de nível |
| `/nivel` | mostra o perfil e o progresso, ou define o nível (`/nivel B1`) |
| `/vincular` | liga o Telegram à conta do portal |
| `/nova` | começa uma conversa nova, mantendo o perfil |
| `/ajuda` | mostra a ajuda |

### 4.2 No portal, para o aluno

- **Painel:** nível em uma escada do A1 ao C2, progresso até o próximo, próximas metas e últimas atividades.
- **Trilha:** metas de cada nível, com uma tarefa sugerida para cada uma.
- **Quizzes:** questões de múltipla escolha, com explicação, que também contam como evidência.
- **Revisão:** fichas de vocabulário com revisão espaçada.
- **Histórico:** todas as atividades, com a nota e o comentário da professora.

### 4.3 No portal, para o professor

- Lista e busca de alunos, com o progresso de cada um.
- Cadastro de alunos e edição de objetivos e interesses.
- Mudança de nível com motivo obrigatório, que fica registrada.

O visual do portal segue a ideia de um caderno: o texto impresso é do aluno, e o manuscrito em vermelho são as marcas da professora. A interface tem tema claro, escuro e automático.

## 5. Metodologia de ensino

A trilha combina três referências, cada uma com um papel:

| Referência | Pergunta que responde | No projeto |
|---|---|---|
| **QECR** (Conselho da Europa) | O que o aluno precisa saber fazer? | 54 metas "consigo…", 9 por nível |
| **TBLT** (*Task-Based Language Teaching*) | Como ele pratica? | Tarefas reais, como escrever um e-mail ou simular uma entrevista |
| **SM-2** (repetição espaçada) | Quando ele revisa? | Agenda de revisão de cada palavra do caderno |

### 5.1 Metas

As metas cobrem sete áreas: leitura, compreensão oral, escrita, produção oral, interação, gramática e vocabulário. Das 54, **43 são obrigatórias** e contam para subir de nível; 11 são opcionais. As descrições adaptam os descritores do QECR para o aluno brasileiro, sem serem citações literais.

Exemplo: a meta `B1-W-01`, "Consigo escrever um e-mail simples pedindo ou dando informações", tem como tarefa sugerida escrever um e-mail pedindo informações.

Oito metas também têm quiz no portal, com 21 questões no total.

### 5.2 Regra de progressão

```
Atividade com nota ≥ 70          = 1 evidência
2 evidências na mesma meta       = meta cumprida
80% das metas obrigatórias       = avaliação de nível liberada
Avaliação com nota ≥ 70          = sobe de nível automaticamente
```

A exigência de duas evidências evita que um único acerto conte como domínio. Toda mudança de nível fica registrada com origem, motivo e, quando foi o professor, o autor. O professor pode promover ou rebaixar a qualquer momento.

### 5.3 Revisão de vocabulário

As palavras que a professora ensina entram no caderno do aluno. Na revisão, ele marca *errei*, *difícil*, *bom* ou *fácil*. Os acertos espaçam as revisões: 1 dia, 6 dias e, depois, o intervalo anterior multiplicado pela facilidade da palavra. Um erro volta o intervalo para 1 dia.

## 6. Arquitetura

### 6.1 Visão geral

```
Aluno no Telegram ──► Bot (TypeScript) ──► API REST ──┐
                        │                             ├──► Django ──► PostgreSQL
                        ├──► LLM (API externa)        │
                        └──► SQLite (conversas)       │
Aluno ou professor no navegador ──► páginas web ──────┘
```

São duas aplicações:

- **O bot** cuida da conversa, do raciocínio e da voz.
- **O portal** é um monolito Django, com páginas montadas no servidor e HTMX. Ele é o dono dos dados do aluno e das regras de progressão.

| Dado | Onde fica |
|---|---|
| Histórico das conversas | SQLite do bot |
| Perfil, vocabulário, atividades e níveis | PostgreSQL, com o portal ligado |
| Perfil e vocabulário, sem o portal | SQLite do bot (sem trilha nem registro de atividades) |

### 6.2 O caminho de uma mensagem

```
Telegram ─► whitelist ─► entrada (texto | PDF/MD | voz → Whisper)
                              │
                              ▼
                   AgentController ◄─► memória e perfil do aluno
                              │
                              ▼
                 SkillRouter (escolhe a skill)
                              │
                              ▼
                AgentLoop (ReAct) ◄─► ferramentas
                              │
                              ▼
               saída (texto | arquivo | áudio | erro)
```

1. **Entrada.** A whitelist descarta usuários não autorizados antes de usar banco ou LLM. Voz e documentos viram texto.
2. **Roteamento.** Uma chamada curta ao LLM lê só o nome e a descrição das skills e escolhe uma, ou nenhuma.
3. **Contexto.** O prompt reúne a persona, o perfil do aluno, a trilha e as instruções da skill escolhida.
4. **Raciocínio.** O agente alterna entre pensar, usar ferramentas e observar o resultado, até responder ou atingir o limite de iterações (padrão: 5).
5. **Saída.** A resposta segue como texto, arquivo ou áudio.

### 6.3 Ferramentas do agente

| Ferramenta | Função |
|---|---|
| `atualizar_perfil_aluno` | grava nível, erros, temas, objetivos e interesses |
| `registrar_vocabulario` | adiciona palavras ao caderno |
| `registrar_atividade` | registra nota e meta praticada (só com o portal) |
| `criar_arquivo` | gera material para envio |
| `data_hora_atual` | informa data e hora |

### 6.4 Dados no portal

| App Django | Conteúdo |
|---|---|
| `accounts` | perfil do aluno e códigos de vínculo com o Telegram |
| `curriculum` | metas, tarefas e questões de quiz |
| `progress` | atividades, situação das metas, mudanças de nível, vocabulário e as regras de progressão |
| `api` | endpoints e autenticação do bot |

### 6.5 Tecnologias

| Camada | Tecnologias |
|---|---|
| Bot | Node.js, TypeScript, grammY, better-sqlite3 |
| LLMs | Gemini, DeepSeek, Groq e Anthropic Claude |
| Voz | Whisper (entrada) e Edge-TTS (saída) |
| Portal | Python, Django 5.2, Django REST Framework, HTMX |
| Banco e infraestrutura | PostgreSQL 17 em Docker |

## 7. As skills

Uma skill é uma pasta em `.agents/skills/` com um arquivo `SKILL.md`. Ela separa **o que a professora sabe fazer** do código que a executa.

```markdown
---
name: grammar
description: Explica um ponto de gramática do inglês (...) com exercícios curtos no chat.
expects_reply: true
---

Instruções detalhadas...
```

- **`description`** é o que o roteador lê para decidir quando usar a skill.
- **O corpo** só entra no prompt quando a skill é escolhida, o que mantém o contexto enxuto.
- **`expects_reply`** avisa que a skill termina com perguntas. Assim, uma resposta curta como "1. went 2. gone" volta para a skill certa.
- **Recarga a quente:** editar o arquivo muda o comportamento sem reiniciar o bot.

| Skill | Função |
|---|---|
| `writing` | corrige textos e propõe tarefas de escrita |
| `grammar` | explica gramática com foco nos erros de quem fala português |
| `reading` | texto no nível do aluno, com perguntas de compreensão |
| `vocabulary` | temas, collocations, phrasal verbs e falsos cognatos |
| `conversation-practice` | role-play de viagem, entrevista, restaurante e outras situações |
| `lesson-plan` | aula completa em arquivo `.md` |
| `placement-test` | nivelamento e avaliação para subir de nível |

Com o portal, as skills que corrigem atividades passaram a registrar a nota e a meta praticada, o que alimenta a trilha.

Duas skills de apoio foram usadas no desenvolvimento, fora do bot: `skill-creator`, para criar e refinar as skills, e `frontend-design`, para revisar o visual do portal.

## 8. Decisões técnicas

| Decisão | Motivo |
|---|---|
| **Roteador separado do agente** | Só a skill necessária entra no prompt. O roteador também pode usar um modelo mais barato |
| **Vários LLMs com fallback** | Se um provedor falha, o próximo assume. Trocar de modelo é só configuração |
| **Portal como dono dos dados** | As regras de nível ficam em um só lugar, usadas pela API e pelas telas |
| **Portal opcional** | A mesma interface (`StudentStore`) tem uma versão em SQLite e outra via API, então o bot também roda sozinho |
| **Django com HTMX, sem SPA** | Para o tamanho do portal, evita manter uma segunda aplicação de frontend |
| **Fila por usuário** | As mensagens de um aluno são processadas em ordem, sem bloquear os outros |

**Padrões de projeto:** Facade (`AgentController`, `MemoryManager`), Singleton (`Config`, `Database`), Factory (`ProviderFactory`, `ToolFactory`), Strategy (formatos de saída) e Repository (acesso ao banco).

### Um problema real: a voz parou de funcionar

Durante o desenvolvimento, o serviço Edge-TTS passou a exigir um novo token e as bibliotecas usadas começaram a receber HTTP 403. A solução foi aceitar um segundo motor de voz, via linha de comando, e somar novas tentativas com uma voz reserva. Se tudo falhar, a resposta chega em texto com um aviso. O caso mostra por que um agente precisa prever falhas dos serviços externos.

## 9. Segurança e privacidade

- O bot atende apenas os IDs autorizados.
- No portal, o aluno vê só os próprios dados; tentar acessar os de outro aluno retorna "não encontrado".
- O bot acessa a API com um token de serviço; sem ele, a resposta é 401.
- O vínculo com o Telegram usa um código de 6 dígitos, de uso único, que vale 15 minutos.
- Mensagens de erro não expõem chaves nem detalhes internos.
- A transcrição de voz e os bancos rodam localmente. Saem da máquina o texto enviado ao LLM, as respostas convertidas em áudio pelo Edge-TTS e as mensagens, que passam pelo Telegram.

## 10. Testes

O portal tem 16 testes automatizados, que cobrem:

- regra das duas evidências, liberação da avaliação com 80% e promoção de nível;
- intervalos da revisão espaçada;
- autenticação da API e vínculo de contas, com transferência do histórico;
- controle de acesso entre alunos e professor;
- registro dos quizzes.

O bot tem verificação de tipos (TypeScript), mas ainda não tem testes automatizados.

## 11. Limitações

- **A nota vem do LLM.** Não houve comparação com notas de professores humanos, então ela serve como indicação, não como certificação.
- **Não houve estudo com alunos.** O projeto demonstra viabilidade técnica; o ganho de aprendizagem ainda precisa ser medido.
- **A pronúncia não é avaliada.** O áudio é convertido em texto antes da análise.
- **O bot depende do portal quando os dois estão ligados.** Se o portal cair durante uma correção, a nota daquela atividade não é gravada.
- **O ambiente é local.** A configuração atual é de desenvolvimento, não de produção.

## 12. Próximos passos

- Guardar e reenviar as atividades quando o portal estiver fora do ar.
- Comparar as notas da TiaEvelyn com as de professores.
- Fazer um piloto com alunos e medir a evolução.
- Avaliar pronúncia e ampliar as atividades de escuta.
- Criar um plano de estudos em que a professora inicia a conversa.

## 13. Conclusão

A TiaEvelyn mostra que um agente pode ir além de responder perguntas: ele lembra quem é o aluno, adapta a prática e transforma cada atividade em progresso medido por um critério claro. As skills em Markdown deixam o comportamento da professora fácil de ajustar, e o portal dá a alunos e professores uma visão comum da aprendizagem.

## 14. Referências

- COUNCIL OF EUROPE. *Common European Framework of Reference for Languages: Companion Volume*. 2020. https://www.coe.int/lang-cefr
- COUNCIL OF EUROPE. *Planning and teaching with the CEFR*. https://rm.coe.int/planning-and-teaching-with-the-cefr/1680a97197
- WINKE, P. *TBLT and can-do statements*. TBLT 2019. https://carleton.ca/tblt/wp-content/uploads/TBLT2019_Winke.pdf
- WOZNIAK, P. A. Algoritmo SM-2 (SuperMemo). 1987.

---

## Apêndice: principais arquivos

| Caminho | Conteúdo |
|---|---|
| `specs/` | PRD, arquitetura, metodologia e specs de cada módulo |
| `.agents/skills/` | skills da professora |
| `src/core/` | `AgentController`, `AgentLoop` (ReAct) e montagem do prompt |
| `src/skills/` | carregamento, escolha e execução das skills |
| `src/memory/` | conversas, perfil e vocabulário |
| `src/llm/` | provedores de LLM e fallback |
| `src/tools/` | ferramentas do agente |
| `src/telegram/` | entrada e saída do Telegram, incluindo voz |
| `src/api/` | cliente da API do portal |
| `web/progress/services.py` | regras de progressão e revisão espaçada |
| `web/curriculum/seed_data.py` | metas, tarefas e quizzes |
| `web/api/` | API usada pelo bot |
