import type { ProfilePatch, StudentProfile } from './StudentProfileRepository.js';
import type { VocabularyItem } from './VocabularyRepository.js';

/** Uma meta "consigo..." pendente na trilha do nível (vem do portal). */
export interface PendingCanDo {
  code: string;
  area: string;
  description: string;
  required: boolean;
  status: 'pendente' | 'em_andamento' | 'cumprido';
  evidences: number;
  tasks: { title: string; skill: string; channel: 'telegram' | 'web'; prompt: string }[];
}

/** Progresso do aluno na trilha do nível atual (QECR + TBLT), calculado pelo portal. */
export interface StudentProgress {
  level: string;
  hasLevel: boolean;
  nextLevel: string | null;
  percent: number;
  requiredDone: number;
  requiredTotal: number;
  needed: number;
  testUnlocked: boolean;
  minEvidences: number;
  passingScore: number;
  pending: PendingCanDo[];
  canDoCodes: string[];
  linked: boolean;
  portalUrl: string;
}

export interface ActivityRecord {
  skill: string;
  score: number;
  canDo?: string;
  isLevelTest?: boolean;
  summary?: string;
}

export interface ActivityResult {
  canDo: string | null;
  canDoStatus: string | null;
  evidences: number | null;
  promotedTo: string | null;
  message: string;
  progress: StudentProgress;
}

/**
 * Onde ficam o perfil, o vocabulário e o progresso do aluno.
 * - `SqliteStudentStore`: o banco local do bot (sem portal).
 * - `PortalStudentStore`: a API do portal Django + PostgreSQL.
 */
export interface StudentStore {
  /** true quando o progresso e as atividades são registrados no portal. */
  readonly tracksProgress: boolean;
  getProfile(userId: string): Promise<StudentProfile | null>;
  updateProfile(userId: string, patch: ProfilePatch): Promise<StudentProfile>;
  setPendingSkill(userId: string, skillName: string | null): Promise<void>;
  addVocabulary(userId: string, items: VocabularyItem[], source: string): Promise<number>;
  countVocabulary(userId: string): Promise<number>;
  recentTerms(userId: string, limit: number): Promise<string[]>;
  getProgress(userId: string): Promise<StudentProgress | null>;
  recordActivity(userId: string, activity: ActivityRecord): Promise<ActivityResult | null>;
  /** Liga o Telegram a uma conta do portal com o código gerado na web. */
  link(userId: string, code: string): Promise<{ name: string; level: string | null }>;
}

export class StudentStoreError extends Error {}
