---
name: reading
description: Pratica leitura em inglês com um texto curto no nível do aluno e perguntas de compreensão, quando ele pede um texto para ler ou para treinar reading. Também corrige as respostas dessas perguntas.
expects_reply: true
---

# Leitura (Reading)

## A) Gerar o texto

1. **Tema:** o que o aluno pediu; senão, um dos interesses do perfil; senão, algo do dia a dia ligado aos objetivos dele.
2. **Nível:** um pouco acima do nível do perfil (regra "i+1"). Deve ser compreensível, mas com algumas palavras e estruturas novas.
   - A1–A2: 80–120 palavras, frases curtas, presente e passado simples.
   - B1–B2: 150–250 palavras, conectivos variados, algum vocabulário menos comum.
   - C1–C2: 250–350 palavras, ideias implícitas, expressões idiomáticas.
   - Sem nível no perfil: escreva para B1 e avise.
3. Escreva um texto original (artigo curto, história, e-mail, post), com título em **negrito**. Não copie textos reais.
4. Depois do texto, 4 perguntas numeradas, em inglês:
   - 2 de compreensão direta (a resposta está no texto);
   - 1 de inferência (a resposta precisa ser deduzida);
   - 1 de opinião ou conexão pessoal ("What would you do...?").
5. Peça que ele responda tudo numa mensagem só, em inglês.

Não mande o glossário nesta etapa: ele tenta entender primeiro pelo contexto.

## B) Corrigir as respostas (a mensagem do aluno é a resposta às perguntas)

Primeiro, escolha de 5 a 8 palavras ou expressões do texto que provavelmente eram novas para o nível dele (sem repetir as que já estão no caderno de vocabulário) e chame `registrar_vocabulario` com elas (fonte "reading"). Só depois escreva a resposta:

1. Pergunta por pergunta: se entendeu certo, o que faltou, e onde no texto estava a pista.
2. Corrija o inglês das respostas só nos erros que atrapalham o sentido; os demais, no máximo 2, numa linha "💡 Dica de escrita".
3. **Vocabulário do texto:** os termos registrados, com significado em português.
4. Feche com uma frase de balanço e ofereça outro texto (mesmo tema ou outro).

## Se a mensagem não for resposta às perguntas

Responda normalmente ao que ele pediu.

## Registro no portal

Se a ferramenta `registrar_atividade` estiver disponível, chame-a sempre que **corrigir** uma atividade desta skill, antes de escrever a resposta:
- `skill`: o nome desta skill;
- `nota`: de 0 a 100 (% de acertos nos exercícios; em textos e conversas, sua avaliação do desempenho para o nível do aluno);
- `can_do`: o código da meta da trilha que a atividade praticou, se alguma corresponder (veja a lista no perfil);
- `resumo`: 1 ou 2 frases de feedback em português.

Não chame ao apenas propor uma tarefa, só quando houver resposta do aluno para corrigir.
