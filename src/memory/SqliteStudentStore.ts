import type BetterSqlite3 from 'better-sqlite3';
import { StudentProfileRepository, type ProfilePatch, type StudentProfile } from './StudentProfileRepository.js';
import { VocabularyRepository, type VocabularyItem } from './VocabularyRepository.js';
import { StudentStoreError, type StudentStore } from './StudentStore.js';

/** Perfil e vocabulário no SQLite local do bot. Sem portal, não há trilha nem registro de atividades. */
export class SqliteStudentStore implements StudentStore {
  readonly tracksProgress = false;
  private readonly profiles: StudentProfileRepository;
  private readonly vocabulary: VocabularyRepository;

  constructor(db: BetterSqlite3.Database) {
    this.profiles = new StudentProfileRepository(db);
    this.vocabulary = new VocabularyRepository(db);
  }

  async getProfile(userId: string): Promise<StudentProfile | null> {
    return this.profiles.find(userId);
  }

  async updateProfile(userId: string, patch: ProfilePatch): Promise<StudentProfile> {
    this.profiles.update(userId, patch);
    return this.profiles.find(userId)!;
  }

  async setPendingSkill(userId: string, skillName: string | null): Promise<void> {
    this.profiles.setPendingSkill(userId, skillName);
  }

  async addVocabulary(userId: string, items: VocabularyItem[], source: string): Promise<number> {
    return this.vocabulary.add(userId, items, source);
  }

  async countVocabulary(userId: string): Promise<number> {
    return this.vocabulary.count(userId);
  }

  async recentTerms(userId: string, limit: number): Promise<string[]> {
    return this.vocabulary.recentTerms(userId, limit);
  }

  async getProgress(): Promise<null> {
    return null;
  }

  async recordActivity(): Promise<null> {
    return null;
  }

  async link(): Promise<never> {
    throw new StudentStoreError('O portal web não está configurado neste bot (PORTAL_API_URL vazio).');
  }
}
