import { ConversationRepository } from './ConversationRepository.js';
import { MessageRepository, type StoredRole } from './MessageRepository.js';
import type { Database } from './Database.js';
import type { ChatMessage } from '../llm/ILlmProvider.js';
import type { ToolTrace } from '../core/AgentLoop.js';
import type { ProfilePatch, StudentProfile } from './StudentProfileRepository.js';
import type { VocabularyItem } from './VocabularyRepository.js';
import type { ActivityRecord, ActivityResult, StudentProgress, StudentStore } from './StudentStore.js';
import { Logger } from '../utils/Logger.js';

/** Limite de caracteres por mensagem persistida (EC-03). */
const MAX_CONTENT_CHARS = 100_000;
/** Os argumentos de uma ferramenta podem trazer um arquivo inteiro; no registro basta o começo. */
const MAX_TOOL_FIELD_CHARS = 500;
/** Uma skill esperando resposta (ex.: teste de nivelamento) expira depois deste tempo. */
const PENDING_SKILL_TTL_MS = 24 * 60 * 60 * 1000;
/** Quantos termos recentes do vocabulário entram no prompt (para não repetir palavras já ensinadas). */
const RECENT_TERMS_IN_PROMPT = 30;

/** O que o prompt precisa saber do aluno a cada resposta. */
export interface StudentContext {
  profile: StudentProfile | null;
  vocabularyCount: number;
  recentTerms: string[];
  /** Trilha do nível no portal (null sem portal ou se ele estiver fora do ar). */
  progress: StudentProgress | null;
}

interface StoredToolCall {
  name: string;
  arguments: string;
  result: string;
}

/**
 * Facade da memória: esconde os repositórios e entrega ao AgentLoop
 * apenas a janela recente (`MEMORY_WINDOW_SIZE`) da conversa.
 * A conversa fica no SQLite local; perfil, vocabulário e progresso ficam no `StudentStore`
 * (SQLite ou portal Django), por isso esses métodos são assíncronos.
 */
export class MemoryManager {
  private readonly logger = new Logger('MemoryManager');
  private readonly conversations: ConversationRepository;
  private readonly messages: MessageRepository;

  constructor(
    database: Database,
    private readonly store: StudentStore,
    private readonly windowSize: number,
    private readonly providerName: string,
  ) {
    this.conversations = new ConversationRepository(database.connection);
    this.messages = new MessageRepository(database.connection);
  }

  get tracksProgress(): boolean {
    return this.store.tracksProgress;
  }

  /** Retorna o ID da conversa ativa do usuário, criando uma se necessário. */
  getActiveConversationId(userId: string): string {
    const active = this.conversations.findActiveByUser(userId);
    return (active ?? this.conversations.create(userId, this.providerName)).id;
  }

  /** Encerra a conversa atual; a próxima mensagem usa uma nova (o histórico antigo continua salvo). */
  async startNewConversation(userId: string): Promise<string> {
    this.conversations.deactivateAllForUser(userId);
    await this.store.setPendingSkill(userId, null);
    return this.conversations.create(userId, this.providerName).id;
  }

  save(conversationId: string, role: StoredRole, content: string): void {
    try {
      this.messages.insert(conversationId, role, MemoryManager.sanitize(content));
    } catch (err) {
      // EC-02 (PRD): banco ocupado além do timeout -> descarta de forma soft.
      this.logger.error(`Falha ao persistir mensagem (${role}).`, err);
    }
  }

  getProfile(userId: string): Promise<StudentProfile | null> {
    return this.store.getProfile(userId);
  }

  updateProfile(userId: string, patch: ProfilePatch): Promise<StudentProfile> {
    return this.store.updateProfile(userId, patch);
  }

  async getStudentContext(userId: string): Promise<StudentContext> {
    const [profile, vocabularyCount, recentTerms, progress] = await Promise.all([
      this.store.getProfile(userId),
      this.store.countVocabulary(userId),
      this.store.recentTerms(userId, RECENT_TERMS_IN_PROMPT),
      this.store.getProgress(userId).catch((err) => {
        this.logger.warn(`Progresso indisponível: ${String(err)}`);
        return null;
      }),
    ]);
    return { profile, vocabularyCount, recentTerms, progress };
  }

  /** Registra termos no vocabulário do aluno; retorna quantos eram novos. */
  addVocabulary(userId: string, items: VocabularyItem[], source: string): Promise<number> {
    return this.store.addVocabulary(userId, items, source);
  }

  countVocabulary(userId: string): Promise<number> {
    return this.store.countVocabulary(userId);
  }

  getProgress(userId: string): Promise<StudentProgress | null> {
    return this.store.getProgress(userId);
  }

  /** Registra uma atividade corrigida (só com portal; sem portal retorna null). */
  recordActivity(userId: string, activity: ActivityRecord): Promise<ActivityResult | null> {
    return this.store.recordActivity(userId, activity);
  }

  linkAccount(userId: string, code: string): Promise<{ name: string; level: string | null }> {
    return this.store.link(userId, code);
  }

  /** Marca que a última resposta fez perguntas por esta skill (dica para o roteador na próxima mensagem). */
  async setPendingSkill(userId: string, skillName: string): Promise<void> {
    await this.store.setPendingSkill(userId, skillName);
  }

  /** Retorna e limpa a skill pendente (vale para a próxima mensagem, e só se não tiver expirado). */
  async takePendingSkill(userId: string): Promise<string | null> {
    const profile = await this.store.getProfile(userId);
    if (!profile?.pendingSkill) return null;
    await this.store.setPendingSkill(userId, null);
    const age = Date.now() - Date.parse(profile.pendingSince ?? '');
    return age >= 0 && age <= PENDING_SKILL_TTL_MS ? profile.pendingSkill : null;
  }

  /** Persiste as ferramentas executadas numa resposta, como mensagens role "tool". */
  saveToolTraces(conversationId: string, traces: ToolTrace[]): void {
    for (const trace of traces) {
      const record: StoredToolCall = {
        name: trace.name,
        arguments: MemoryManager.clip(trace.arguments),
        result: MemoryManager.clip(trace.observation),
      };
      this.save(conversationId, 'tool', JSON.stringify(record));
    }
  }

  /**
   * Histórico recente (user/assistant) no formato aceito pelos provedores de LLM.
   * As ferramentas usadas em cada resposta entram como uma nota no início dela, já que
   * os provedores exigem que mensagens "tool" venham pareadas com a chamada original.
   */
  getContext(conversationId: string): ChatMessage[] {
    const window = this.messages.findRecent(conversationId, this.windowSize, ['user', 'assistant']);
    if (window.length === 0) return [];

    const tools = this.messages.findSince(conversationId, 'tool', window[0]!.id);
    let next = 0;
    return window.map((m) => {
      if (m.role !== 'assistant') return { role: 'user', content: m.content };
      const used: string[] = [];
      while (next < tools.length && tools[next]!.id < m.id) {
        used.push(MemoryManager.describeTool(tools[next++]!.content));
      }
      const note = used.length ? `[registro interno: ferramentas usadas nesta resposta: ${used.join('; ')}]\n\n` : '';
      return { role: 'assistant', content: note + m.content };
    });
  }

  private static describeTool(content: string): string {
    try {
      const call = JSON.parse(content) as StoredToolCall;
      return `${call.name}(${call.arguments}) -> ${call.result}`;
    } catch {
      return content;
    }
  }

  private static clip(text: string): string {
    const flat = text.replace(/\s+/g, ' ').trim();
    return flat.length > MAX_TOOL_FIELD_CHARS ? `${flat.slice(0, MAX_TOOL_FIELD_CHARS)}…` : flat;
  }

  private static sanitize(content: string): string {
    const clean = content.replace(/\u0000/g, '');
    return clean.length > MAX_CONTENT_CHARS ? `${clean.slice(0, MAX_CONTENT_CHARS)}\n…[truncado]` : clean;
  }
}
