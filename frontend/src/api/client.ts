import type {
  AIPlaygroundResponse,
  AISettings,
  AITestResponse,
  AuthStatusResponse,
  BackupImportResponse,
  BossFilesResponse,
  BossFileSaveResponse,
  BossVerifyResponse,
  DashboardResponse,
  DueReviewItem,
  HintResponse,
  LessonDetail,
  NotebookResponse,
  NotebookSaveResponse,
  ReviewCompleteResponse,
  ReviewRating,
  RoadmapResponse,
  RunResult,
  SecurityAuditResponse,
  SignedBackupEnvelope,
  SolutionResponse,
} from '../types/api';

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

let unauthorizedHandler: (() => void) | null = null;
export function setUnauthorizedHandler(fn: (() => void) | null): void {
  unauthorizedHandler = fn;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    credentials: 'same-origin',
    headers: {
      'Content-Type': 'application/json',
      'X-Forge-Requested-With': 'ForgeStudio',
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  const text = await res.text();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }

  if (!res.ok) {
    if (res.status === 401 && path !== '/api/auth/login' && unauthorizedHandler) {
      unauthorizedHandler();
    }
    let detail = `HTTP ${res.status}`;
    if (data && typeof data === 'object') {
      if ('detail' in data && (data as { detail: unknown }).detail != null) {
        detail = String((data as { detail: unknown }).detail);
      } else if ('message' in data && (data as { message: unknown }).message != null) {
        detail = String((data as { message: unknown }).message);
      }
    }
    throw new ApiError(res.status, detail);
  }

  return data as T;
}

export const api = {
  getDashboard: () => request<DashboardResponse>('/api/dashboard'),

  getRoadmap: () => request<RoadmapResponse>('/api/roadmap'),

  getLesson: (lessonId: string) => request<LessonDetail>(`/api/lessons/${encodeURIComponent(lessonId)}`),

  saveDraft: (lessonId: string, code: string) =>
    request<{ ok?: boolean }>(`/api/lessons/${encodeURIComponent(lessonId)}/draft`, {
      method: 'POST',
      body: JSON.stringify({ code }),
    }),

  runLesson: (lessonId: string, code: string) =>
    request<RunResult>(`/api/lessons/${encodeURIComponent(lessonId)}/run`, {
      method: 'POST',
      body: JSON.stringify({ code }),
    }),

  unlockHint: (lessonId: string, level: number) =>
    request<HintResponse>(`/api/lessons/${encodeURIComponent(lessonId)}/hint`, {
      method: 'POST',
      body: JSON.stringify({ level }),
    }),

  unlockSolution: (lessonId: string) =>
    request<SolutionResponse>(`/api/lessons/${encodeURIComponent(lessonId)}/solution`, {
      method: 'POST',
    }),

  resetCleanSlate: (lessonId: string) =>
    request<{ ok?: boolean; clean_slate_required?: boolean }>(
      `/api/lessons/${encodeURIComponent(lessonId)}/reset-clean-slate`,
      { method: 'POST' },
    ),

  saveNotebook: (
    lessonId: string,
    payload: { completed: boolean; notebook_page: string; personal_summary: string },
  ) =>
    request<NotebookSaveResponse>(`/api/lessons/${encodeURIComponent(lessonId)}/notebook`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getNotebook: () => request<NotebookResponse>('/api/notebook'),

  getReviews: async (): Promise<{ due_reviews: DueReviewItem[] }> => {
    const raw = await request<unknown>('/api/reviews');
    if (Array.isArray(raw)) {
      return { due_reviews: raw as DueReviewItem[] };
    }
    if (raw && typeof raw === 'object') {
      const obj = raw as { due_reviews?: DueReviewItem[]; reviews?: DueReviewItem[] };
      return { due_reviews: obj.due_reviews ?? obj.reviews ?? [] };
    }
    return { due_reviews: [] };
  },

  completeReview: (lessonId: string, rating: ReviewRating) =>
    request<ReviewCompleteResponse>(`/api/reviews/${encodeURIComponent(lessonId)}/complete`, {
      method: 'POST',
      body: JSON.stringify({ rating }),
    }),

  getBossFiles: (bossId: string) =>
    request<BossFilesResponse>(`/api/boss/${encodeURIComponent(bossId)}/files`),

  saveBossFile: (bossId: string, filename: string, content: string) =>
    request<BossFileSaveResponse>(`/api/boss/${encodeURIComponent(bossId)}/files`, {
      method: 'POST',
      body: JSON.stringify({ filename, content }),
    }),

  verifyBoss: (bossId: string) =>
    request<BossVerifyResponse>(`/api/boss/${encodeURIComponent(bossId)}/verify`, {
      method: 'POST',
    }),

  getAISettings: () => request<AISettings>('/api/settings/ai'),

  saveAISettings: (settings: AISettings) =>
    request<AISettings>('/api/settings/ai', {
      method: 'POST',
      body: JSON.stringify(settings),
    }),

  testAISettings: () =>
    request<AITestResponse>('/api/settings/ai/test', {
      method: 'POST',
    }),

  runAIPlayground: (payload: { system_prompt: string; user_prompt: string; temperature: number }) =>
    request<AIPlaygroundResponse>('/api/settings/ai/playground', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getAuthStatus: () => request<AuthStatusResponse>('/api/auth/status'),

  login: (password: string) =>
    request<{ authenticated: boolean; auth_required: boolean }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ password }),
    }),

  logout: () =>
    request<{ authenticated: boolean; auth_required: boolean }>('/api/auth/logout', {
      method: 'POST',
    }),

  getSecurityAudit: () => request<SecurityAuditResponse>('/api/security/audit'),

  exportBackup: () => request<SignedBackupEnvelope>('/api/backup/export'),

  importBackup: (envelope: unknown) =>
    request<BackupImportResponse>('/api/backup/import', {
      method: 'POST',
      body: JSON.stringify(envelope),
    }),
};
