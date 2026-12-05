# Metodologia pedagógica: QECR + TBLT + revisão espaçada

## Objetivo

Dar ao aluno uma trilha clara: em que nível ele está, o que precisa conseguir fazer para subir, e o que já fez.
A trilha combina três referências.

## 1. QECR / CEFR (níveis e metas)

- Os seis níveis do Quadro Europeu Comum de Referência (A1, A2, B1, B2, C1, C2) vêm do Conselho da Europa, *CEFR Companion Volume* (2020).
- Cada nível tem cerca de 9 metas **"consigo…"** (*can-do descriptors*), em 7 áreas:
  - leitura, compreensão oral, escrita;
  - produção oral, interação;
  - gramática e vocabulário.
- As descrições do portal (`web/curriculum/seed_data.py`) **adaptam** os descritores do QECR para a realidade do aluno brasileiro. Não são citações literais.
- Metas **obrigatórias** contam para subir de nível. As **opcionais** (em geral, as de compreensão oral) servem para praticar.

## 2. TBLT (*Task-Based Language Teaching*)

- Cada meta tem tarefas reais, como escrever um e-mail, fazer check-in num hotel ou debater um tema.
- As skills do bot executam essas tarefas: `writing`, `reading`, `grammar`, `vocabulary` e `conversation-practice`.
- Algumas metas também têm quiz de múltipla escolha no portal (canal web).
- Ao corrigir uma atividade, a Tia Evelyn chama `registrar_atividade` com a skill, a nota de 0 a 100 e o código da meta. Cada registro é uma **evidência**.

## 3. Revisão espaçada (SM-2)

- As palavras ensinadas (`registrar_vocabulario`) entram no caderno com agendamento SM-2 (Wozniak, 1987).
- Na tela **Revisão**, o aluno marca *errei / difícil / bom / fácil* (qualidade 1, 3, 4 e 5). O intervalo cresce assim:
  - 1 dia;
  - depois 6 dias;
  - depois o intervalo anterior × facilidade.
- Errar volta o intervalo para 1 dia e reduz a facilidade, que nunca fica abaixo de 1,3.

## Regra de progressão

Os valores ficam em `PROGRESSION`, no arquivo `web/portal/settings.py`.

| Regra | Valor |
|---|---|
| Evidências para cumprir uma meta | 2 atividades com nota ≥ 70 |
| Liberar a avaliação de nível | ≥ 80% das metas obrigatórias do nível cumpridas |
| Subir de nível | avaliação (skill `placement-test`, modo avaliação) com nota ≥ 70 |

- Sem nível definido, a trilha começa pelo A1. O `/nivelamento` define o ponto de partida.
- O professor pode promover ou rebaixar a qualquer momento. Cada mudança de nível é registrada em `LevelChange`, com motivo e autor.
- Um nível definido pelo aluno, pelo professor ou por avaliação não é trocado por "observação" da Tia Evelyn nas conversas.

## Referências

- Council of Europe. *CEFR Companion Volume*, 2020. https://www.coe.int/lang-cefr
- Council of Europe. *Planning and teaching with the CEFR*. https://rm.coe.int/planning-and-teaching-with-the-cefr/1680a97197
- Winke, P. *TBLT and can-do statements*, TBLT 2019. https://carleton.ca/tblt/wp-content/uploads/TBLT2019_Winke.pdf
- Wozniak, P. A. Algoritmo SM-2 (SuperMemo), 1987.
