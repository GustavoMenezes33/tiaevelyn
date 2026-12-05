import type { PortalClient } from '../api/PortalClient.js';
import { PortalError } from '../api/PortalClient.js';
import type { ProfilePatch, StudentProfile } from './StudentProfileRepository.js';
import type { VocabularyItem } from './VocabularyRepository.js';
import {
  StudentStoreError,
  type ActivityRecord,
  type ActivityResult,
  type StudentProgress,
  type StudentStore,
} from './StudentStore.js';

/** Perfil, vocabulário e progresso no portal Django + PostgreSQL, via API. */
export class PortalStudentStore implements StudentStore {
  readonly tracksProgress = true;

  constructor(private readonly api: PortalClient) {}

  private static path(userId: string, resource: string): string {
    return `/students/${encodeURIComponent(userId)}/${resource}`;
  }

  getProfile(userId: string): Promise<StudentProfile> {
    return this.api.get<StudentProfile>(PortalStudentStore.path(userId, 'profile'));
  }

  updateProfile(userId: string, patch: ProfilePatch): Promise<StudentProfile> {
    return this.api.patch<StudentProfile>(PortalStudentStore.path(userId, 'profile'), patch);
  }

  async setPendingSkill(userId: string, skillName: string | null): Promise<void> {
    await this.api.patch(PortalStudentStore.path(userId, 'profile'), { pendingSkill: skillName });
  }

  async addVocabulary(userId: string, items: VocabularyItem[], source: string): Promise<number> {
    const res = await this.api.post<{ added: number }>(PortalStudentStore.path(userId, 'vocabulary'), { items, source });
    return res.added;
  }

  async countVocabulary(userId: string): Promise<number> {
    return (await this.vocabularySummary(userId, 1)).count;
  }

  async recentTerms(userId: string, limit: number): Promise<string[]> {
    return (await this.vocabularySummary(userId, limit)).recentTerms;
  }

  getProgress(userId: string): Promise<StudentProgress> {
    return this.api.get<StudentProgress>(PortalStudentStore.path(userId, 'progress'));
  }

  recordActivity(userId: string, activity: ActivityRecord): Promise<ActivityResult> {
    return this.api.post<ActivityResult>(PortalStudentStore.path(userId, 'attempts'), activity);
  }

  async link(userId: string, code: string): Promise<{ name: string; level: string | null }> {
    try {
      return await this.api.post('/link', { code, telegramUserId: userId });
    } catch (err) {
      if (err instanceof PortalError && err.status === 400) {
        throw new StudentStoreError(err.detail?.includes('code') ? 'O código deve ter 6 dígitos.' : (err.detail ?? 'Código inválido.'));
      }
      throw err;
    }
  }

  private vocabularySummary(userId: string, limit: number) {
    return this.api.get<{ count: number; recentTerms: string[]; dueCount: number }>(
      `${PortalStudentStore.path(userId, 'vocabulary')}?limit=${limit}`,
    );
  }
}
