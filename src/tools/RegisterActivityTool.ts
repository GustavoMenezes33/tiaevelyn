import { BaseTool, type ToolExecutionContext, type ToolResult } from './BaseTool.js';
import type { ActivityRecord, ActivityResult } from '../memory/StudentStore.js';

/** O que a ferramenta precisa da memória (o MemoryManager atende). */
export interface ActivityStore {
  recordActivity(userId: string, activity: ActivityRecord): Promise<ActivityResult | null>;
}

const SKILLS = ['writing', 'grammar', 'reading', 'vocabulary', 'conversation-practice', 'placement-test', 'lesson-plan'] as const;

/**
 * Registra no portal uma atividade que a Tia Evelyn acabou de corrigir, com nota de 0 a 100.
 * É a evidência que move o aluno na trilha do nível (metodologia QECR + TBLT).
 */
export class RegisterActivityTool extends BaseTool {
  readonly name = 'registrar_atividade';
  readonly description =
    'Registra no portal do aluno uma atividade que você ACABOU DE CORRIGIR (exercícios respondidos, texto escrito, ' +
    'perguntas de leitura, role-play concluído ou avaliação de nível), com uma nota de 0 a 100. ' +
    'Chame uma vez por atividade corrigida, antes de escrever a resposta. Não chame ao apenas propor uma tarefa.';
  readonly parameters = {
    type: 'object',
    properties: {
      skill: { type: 'string', enum: [...SKILLS], description: 'Skill em que a atividade foi feita.' },
      nota: {
        type: 'integer',
        minimum: 0,
        maximum: 100,
        description: 'Nota de 0 a 100: % de acertos nos exercícios, ou sua avaliação do desempenho em textos e conversas.',
      },
      can_do: {
        type: 'string',
        description:
          'Código da meta da trilha que a atividade praticou (ex.: "B1-W-01"), escolhido da lista de metas do perfil. ' +
          'Omita se nenhuma meta corresponder.',
      },
      avaliacao_nivel: {
        type: 'boolean',
        description: 'true SOMENTE na avaliação para subir de nível (liberada no portal), nunca no /nivelamento comum.',
      },
      resumo: { type: 'string', description: 'Feedback curto em português (1–2 frases) que aparecerá no histórico do portal.' },
    },
    required: ['skill', 'nota'],
  };

  constructor(private readonly store: ActivityStore) {
    super();
  }

  async execute(args: Record<string, unknown>, context: ToolExecutionContext): Promise<ToolResult> {
    const skill = this.requireString(args, 'skill');
    const score = Number(args.nota);
    if (!Number.isInteger(score) || score < 0 || score > 100) throw new Error('"nota" deve ser um inteiro de 0 a 100.');
    const canDo = typeof args.can_do === 'string' ? args.can_do.trim().toUpperCase().slice(0, 16) : undefined;
    const summary = typeof args.resumo === 'string' ? args.resumo.replace(/\s+/g, ' ').trim().slice(0, 500) : '';

    const result = await this.store.recordActivity(context.userId, {
      skill,
      score,
      canDo: canDo || undefined,
      isLevelTest: args.avaliacao_nivel === true,
      summary,
    });
    if (!result) return { output: 'Portal não configurado: atividade não registrada (siga normalmente).' };

    const parts = [`Atividade registrada (nota ${score}).`];
    if (result.canDo) parts.push(`Meta ${result.canDo}: ${result.canDoStatus} (${result.evidences}/${result.progress.minEvidences} evidências).`);
    if (result.promotedTo) parts.push(`O ALUNO SUBIU PARA ${result.promotedTo}! Comemore com ele.`);
    else if (result.message) parts.push(result.message);
    const p = result.progress;
    parts.push(
      p.testUnlocked
        ? `Avaliação para o ${p.nextLevel} liberada.`
        : `Progresso no ${p.level}: ${p.requiredDone}/${p.requiredTotal} metas (${p.percent}%).`,
    );
    return { output: parts.join(' ') };
  }
}
