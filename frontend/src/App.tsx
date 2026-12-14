import { useCallback, useEffect, useState } from 'react';
import { Loader2, RefreshCw } from 'lucide-react';
import { api, setUnauthorizedHandler } from './api/client';
import { AISettingsModal } from './components/AISettingsModal';
import { AuthLockScreen } from './components/AuthLockScreen';
import { BossArenaModal } from './components/BossArenaModal';
import { HudHeader } from './components/HudHeader';
import { NotebookModal } from './components/NotebookModal';
import { PracticeStudio } from './components/PracticeStudio';
import { RoadmapView } from './components/RoadmapView';
import { SecurityModal } from './components/SecurityModal';
import { WarmupModal } from './components/WarmupModal';
import { useColorScheme } from './hooks/useColorScheme';
import type {
  AuthStatusResponse,
  BossBlueprint,
  DashboardResponse,
  RoadmapModule,
  UserProfile,
} from './types/api';

export function App() {
  const { resolvedScheme, toggleScheme } = useColorScheme();

  const [authStatus, setAuthStatus] = useState<AuthStatusResponse | null>(null);
  const [authChecking, setAuthChecking] = useState(true);

  const [dashboard, setDashboard] = useState<DashboardResponse | null>(null);
  const [modules, setModules] = useState<RoadmapModule[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [activeView, setActiveView] = useState<'roadmap' | 'studio'>('roadmap');
  const [activeLessonId, setActiveLessonId] = useState<string | null>(null);

  const [bossModal, setBossModal] = useState<{
    module: RoadmapModule;
    boss: BossBlueprint;
  } | null>(null);
  const [warmupOpen, setWarmupOpen] = useState(false);
  const [notebookOpen, setNotebookOpen] = useState(false);
  const [aiSettingsOpen, setAiSettingsOpen] = useState(false);
  const [securityOpen, setSecurityOpen] = useState(false);

  const refreshData = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    setError(null);
    try {
      const [dash, road] = await Promise.all([api.getDashboard(), api.getRoadmap()]);
      setDashboard(dash);
      setModules(road.modules ?? []);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Не удалось подключиться к backend API (/api/dashboard).',
      );
    } finally {
      if (!silent) setLoading(false);
    }
  }, []);

  const checkAuthAndLoad = useCallback(async () => {
    setAuthChecking(true);
    setError(null);
    try {
      const st = await api.getAuthStatus();
      setAuthStatus(st);
      if (st.authenticated && !st.production_misconfigured) {
        await refreshData(false);
      } else {
        setLoading(false);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Не удалось проверить статус авторизации (/api/auth/status).',
      );
      setLoading(false);
    } finally {
      setAuthChecking(false);
    }
  }, [refreshData]);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setAuthStatus((prev) =>
        prev
          ? { ...prev, auth_required: true, authenticated: false }
          : {
              auth_required: true,
              authenticated: false,
              production_mode: true,
              production_misconfigured: false,
              message: null,
            },
      );
    });
    return () => setUnauthorizedHandler(null);
  }, []);

  useEffect(() => {
    checkAuthAndLoad();
  }, [checkAuthAndLoad]);

  const handleSelectLesson = (lessonId: string) => {
    setActiveLessonId(lessonId);
    setActiveView('studio');
  };

  const handleProfileUpdated = useCallback(
    (updatedProfile?: UserProfile) => {
      if (updatedProfile) {
        setDashboard((prev) => (prev ? { ...prev, profile: updatedProfile } : prev));
      }
      refreshData(true);
    },
    [refreshData],
  );

  if (authChecking) {
    return (
      <div className="min-h-screen bg-[var(--bg-canvas)] text-[var(--text-muted)] flex items-center justify-center gap-2.5 text-[0.9375rem]">
        <Loader2 className="h-4 w-4 animate-spin text-[var(--accent)]" />
        <span>Проверяю доступ к студии...</span>
      </div>
    );
  }

  if (
    authStatus &&
    (authStatus.production_misconfigured ||
      (authStatus.auth_required && !authStatus.authenticated))
  ) {
    return (
      <AuthLockScreen
        status={authStatus}
        onAuthenticated={() => {
          checkAuthAndLoad();
        }}
      />
    );
  }

  return (
    <div className="min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)] flex flex-col">
      <HudHeader
        profile={dashboard?.profile ?? null}
        dueReviewCount={dashboard?.due_reviews?.length ?? 0}
        activeView={activeView}
        hasActiveLesson={Boolean(activeLessonId)}
        resolvedScheme={resolvedScheme}
        onToggleScheme={toggleScheme}
        onNavigate={(view) => setActiveView(view)}
        onOpenWarmup={() => setWarmupOpen(true)}
        onOpenNotebook={() => setNotebookOpen(true)}
        onOpenAISettings={() => setAiSettingsOpen(true)}
        onOpenSecurity={() => setSecurityOpen(true)}
      />

      {loading ? (
        <div className="flex flex-1 items-center justify-center gap-2.5 text-[0.9375rem] text-[var(--text-muted)]">
          <Loader2 className="h-4 w-4 animate-spin text-[var(--accent)]" />
          <span>Загружаю AI Engineer Forge...</span>
        </div>
      ) : error ? (
        <div className="mx-auto my-12 max-w-lg rounded-xl border border-[var(--danger-border)] bg-[var(--bg-surface)] p-6 text-center space-y-4">
          <h1 className="text-[1.125rem] font-semibold text-[var(--danger-text)]">
            Backend недоступен
          </h1>
          <p className="text-[0.9375rem] text-[var(--text-secondary)]">{error}</p>
          <p className="text-[0.8125rem] font-mono text-[var(--text-muted)]">
            Убедись, что FastAPI запущен на http://127.0.0.1:8000 (или ./start.sh)
          </p>
          <button
            type="button"
            onClick={() => checkAuthAndLoad()}
            className="inline-flex items-center gap-2 rounded-lg bg-[var(--accent-fill)] px-4 py-2 text-[0.8125rem] font-semibold text-[var(--accent-on-fill)] transition-colors duration-150 hover:bg-[var(--accent-fill-hover)] cursor-pointer"
          >
            <RefreshCw className="h-4 w-4" />
            <span>Повторить</span>
          </button>
        </div>
      ) : activeView === 'studio' && activeLessonId ? (
        <PracticeStudio
          lessonId={activeLessonId}
          aiMode={dashboard?.profile.ai_mode ?? 'mock'}
          resolvedScheme={resolvedScheme}
          onBackToRoadmap={() => {
            setActiveView('roadmap');
            refreshData(true);
          }}
          onSelectLesson={handleSelectLesson}
          onProfileUpdated={handleProfileUpdated}
          onOpenAISettings={() => setAiSettingsOpen(true)}
        />
      ) : (
        <main className="flex-1">
          <RoadmapView
            modules={modules}
            profile={dashboard?.profile ?? null}
            recommendedNext={dashboard?.recommended_next ?? null}
            onSelectLesson={handleSelectLesson}
            onOpenBoss={(mod, boss) => setBossModal({ module: mod, boss })}
            onOpenAISettings={() => setAiSettingsOpen(true)}
          />
        </main>
      )}

      {bossModal && (
        <BossArenaModal
          module={bossModal.module}
          boss={bossModal.boss}
          resolvedScheme={resolvedScheme}
          onClose={() => setBossModal(null)}
          onVerified={() => refreshData(true)}
        />
      )}

      {warmupOpen && (
        <WarmupModal
          initialReviews={dashboard?.due_reviews ?? []}
          onClose={() => setWarmupOpen(false)}
          onCompleted={() => refreshData(true)}
          onOpenLesson={handleSelectLesson}
        />
      )}

      {notebookOpen && (
        <NotebookModal
          onClose={() => setNotebookOpen(false)}
          onOpenLesson={handleSelectLesson}
        />
      )}

      {aiSettingsOpen && (
        <AISettingsModal
          onClose={() => setAiSettingsOpen(false)}
          onSaved={() => refreshData(true)}
        />
      )}

      {securityOpen && (
        <SecurityModal
          onClose={() => setSecurityOpen(false)}
          onBackupImported={(prof) => handleProfileUpdated(prof)}
          onLoggedOut={() => checkAuthAndLoad()}
        />
      )}
    </div>
  );
}

export default App;
