export type AIMode = 'mock' | 'gemini' | 'local_gguf';
export type LessonType = 'python' | 'sql';
export type DifficultyLevel = 'beginner' | 'intermediate' | 'advanced';
export type ReviewRating = 'again' | 'hard' | 'good' | 'easy';
export type CurriculumTier = 'junior' | 'strong_junior' | 'middle' | 'senior';

export interface Achievement {
  id: string;
  title: string;
  description: string;
  unlocked: boolean;
}

export interface UserProfile {
  xp: number;
  rank_code: string;
  rank_title: string;
  next_rank_title: string | null;
  next_rank_xp: number | null;
  progress_pct: number;
  streak_days: number;
  lessons_completed: number;
  total_lessons: number;
  bosses_completed: number;
  total_bosses: number;
  notebooks_logged: number;
  total_notebooks: number;
  pure_brain_count: number;
  ai_mode: AIMode;
  achievements: Achievement[];
}

export interface DueReviewItem {
  lesson_id: string;
  module_code: string;
  title: string;
  due_at: string;
  interval_days: number;
  interview_question: string;
  ideal_answer: string;
}

export interface RecommendedNext {
  lesson_id: string;
  module_code: string;
  title: string;
  estimated_minutes: number;
}

export interface DashboardResponse {
  profile: UserProfile;
  due_reviews: DueReviewItem[];
  recommended_next: RecommendedNext | null;
}

export interface RoadmapLessonItem {
  id: string;
  order: number;
  title: string;
  lesson_type: LessonType;
  difficulty?: DifficultyLevel;
  xp: number;
  estimated_minutes: number;
  status: string;
  best_xp: number;
  hints_used: number;
  notebook_done: boolean;
}

export interface BossBlueprint {
  id: string;
  title: string;
  xp_reward: number;
  completed: boolean;
  workspace_dir: string;
  deliverables: string[];
  description_markdown: string;
  notebook_blueprint: string;
}

export interface RoadmapModule {
  id: string;
  order: number;
  code: string;
  title: string;
  subtitle: string;
  tier?: CurriculumTier;
  grade_unlocked: string;
  skills: string[];
  ai_setup_required: string | boolean;
  completed_lessons: number;
  total_lessons: number;
  boss_completed: boolean;
  lessons: RoadmapLessonItem[];
  boss: BossBlueprint;
}

export interface RoadmapResponse {
  modules: RoadmapModule[];
}

export interface OfficialDocs {
  title: string;
  url: string;
  signature: string;
  ru_explanation: string;
}

export interface NotebookPrompt {
  note_number: string;
  title: string;
  what_to_draw: string;
  why_it_matters: string;
}

export interface InterviewTrap {
  question: string;
  ideal_answer: string;
}

export interface UnlockedHint {
  level: number;
  penalty_pct: number;
  title: string;
  content: string;
}

export interface NotebookEntryState {
  completed: boolean;
  notebook_page: string;
  personal_summary: string;
}

export interface LessonDetail {
  id: string;
  module_id: string;
  module_code: string;
  module_tier?: CurriculumTier;
  order: number;
  title: string;
  lesson_type: LessonType;
  difficulty?: DifficultyLevel;
  ai_setup_required?: string;
  xp: number;
  estimated_minutes: number;
  theory_markdown: string;
  worked_example_markdown?: string;
  official_docs: OfficialDocs;
  notebook_prompt: NotebookPrompt;
  interview_trap: InterviewTrap;
  task_markdown: string;
  starter_code: string;
  sql_tables_hint: string | null;
  saved_code: string | null;
  status: string;
  attempts: number;
  unlocked_hint_levels: number[];
  unlocked_hints: UnlockedHint[];
  total_hints: number;
  max_xp_multiplier: number;
  can_unlock_solution: boolean;
  solution_unlocked: boolean;
  reference_solution: string | null;
  clean_slate_required: boolean;
  notebook_entry: NotebookEntryState;
  prev_lesson_id: string | null;
  next_lesson_id: string | null;
}

export interface TestCaseResult {
  name: string;
  passed: boolean;
  message: string;
}

export interface SqlResult {
  columns: string[];
  rows: unknown[][];
  row_count: number;
  diff_hint: string | null;
}

export interface ErrorExplanationItem {
  error_type: string;
  headline: string;
  explanation: string;
  what_to_check: string;
}

export interface RunResult {
  passed: boolean;
  execution_ms: number;
  stdout: string;
  stderr: string;
  tests: TestCaseResult[];
  error_explanations?: ErrorExplanationItem[];
  sql_result: SqlResult | null;
  xp_awarded: number;
  pure_brain_bonus: boolean;
  new_achievements: Achievement[];
  can_unlock_solution: boolean;
  clean_slate_cleared: boolean;
  profile: UserProfile;
}

export interface HintResponse {
  unlocked_hints: UnlockedHint[];
  max_xp_multiplier: number;
}

export interface SolutionResponse {
  reference_solution: string;
  clean_slate_required: boolean;
  message: string;
}

export interface NotebookSaveResponse {
  notebook_entry: NotebookEntryState;
  xp_awarded: number;
  profile: UserProfile;
}

export interface NotebookVaultEntry {
  note_number: string;
  lesson_id: string;
  module_code: string;
  lesson_title: string;
  title: string;
  what_to_draw: string;
  why_it_matters: string;
  completed: boolean;
  notebook_page: string;
  personal_summary: string;
}

export interface NotebookResponse {
  entries: NotebookVaultEntry[];
}

export interface ReviewsResponse {
  due_reviews: DueReviewItem[];
}

export interface ReviewCompleteResponse {
  xp_awarded?: number;
  next_interval_days?: number;
  profile?: UserProfile;
}

export interface BossVerifyResponse {
  passed: boolean;
  stdout: string;
  stderr: string;
  tests: TestCaseResult[];
  xp_awarded: number;
  profile: UserProfile;
}

export interface BossFileItem {
  filename: string;
  language: string;
  content: string;
  size_bytes: number;
}

export interface BossFilesResponse {
  boss_id: string;
  workspace_dir: string;
  files: BossFileItem[];
}

export interface BossFileSaveResponse {
  ok: boolean;
  boss_id: string;
  filename: string;
  size_bytes: number;
}

export interface AISettings {
  mode: AIMode;
  gemini_api_key: string;
  gemini_api_key_masked?: string;
  has_gemini_key?: boolean;
  clear_gemini_key?: boolean;
  gemini_model: string;
  local_base_url: string;
  local_model: string;
}

export interface AuthStatusResponse {
  auth_required: boolean;
  authenticated: boolean;
  production_mode: boolean;
  production_misconfigured: boolean;
  message: string | null;
}

export interface SecurityAuditEvent {
  seq: number;
  timestamp: string;
  event_type: string;
  actor_ip_hash: string;
  target_id: string;
  payload_sha256: string;
  details: Record<string, unknown>;
  prev_hash: string;
  entry_hmac: string;
}

export interface SecurityAuditResponse {
  chain_valid: boolean;
  total_entries: number;
  head_hmac: string;
  broken_at_seq: number | null;
  recent_events: SecurityAuditEvent[];
  auth_required: boolean;
  production_mode: boolean;
  sandbox_strict: boolean;
}

export interface SignedBackupEnvelope {
  version: string;
  exported_at: string;
  key_fingerprint: string;
  payload: Record<string, unknown>;
  payload_sha256: string;
  signature_hmac: string;
}

export interface BackupImportResponse {
  ok: boolean;
  lessons_restored: number;
  notebooks_restored: number;
  bosses_restored: number;
  profile: UserProfile;
}

export interface AITestResponse {
  ok?: boolean;
  success?: boolean;
  mode?: AIMode;
  message?: string;
  reply?: string;
  latency_ms?: number;
  error?: string;
}

export interface AIPlaygroundResponse {
  output?: string;
  response?: string;
  reply?: string;
  text?: string;
  mode?: AIMode;
  model?: string;
  latency_ms?: number;
  error?: string;
}
