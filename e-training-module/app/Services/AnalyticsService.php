<?php
namespace App\Services;
use App\Enums\AttemptStatus;
use App\Enums\EnrollmentStatus;
use App\Enums\ProgressStatus;
use App\Models\Course;
use App\Models\Enrollment;
use App\Models\Quiz;
use Carbon\CarbonInterface;

/**
 * Learning analytics: completion-risk / at-risk learners, quiz insights
 * (pass rate, hardest questions) and sequential-unlock next-lesson
 * recommendations.
 *
 * The core rules are pure functions over plain arrays so they are unit
 * tested without a database; the Eloquent adapters at the bottom only
 * gather rows and hand them to those rules. Every score carries its
 * reasons — trainers see *why* a learner is flagged, never a bare number.
 * (Clean-room recreation; all seed/demo data is fictional.)
 */
class AnalyticsService
{
    /** Days a recruit is expected to take over a course by default. */
    public const DEFAULT_TARGET_DAYS = 30;

    /**
     * Completion risk for one learner, 0 (safe) – 100 (will not finish
     * without intervention).
     *
     * Expected keys: progress_percent (0-100), enrolled_days_ago,
     * days_since_activity (null = never active), failed_quiz_attempts,
     * status (EnrollmentStatus value), target_days (optional).
     */
    public function completionRisk(array $learner): array
    {
        $status = $learner['status'] ?? EnrollmentStatus::InProgress->value;
        if (in_array($status, [EnrollmentStatus::Completed->value,
                               EnrollmentStatus::Certified->value], true)) {
            return ['risk_score' => 0, 'level' => 'complete',
                    'reasons' => ['Course already completed']];
        }

        $progress = max(0, min(100, (float) ($learner['progress_percent'] ?? 0)));
        $enrolledDays = max(0.0, (float) ($learner['enrolled_days_ago'] ?? 0));
        $targetDays = max(1.0, (float) ($learner['target_days'] ?? self::DEFAULT_TARGET_DAYS));
        $inactive = $learner['days_since_activity'] ?? null;
        $failed = max(0, (int) ($learner['failed_quiz_attempts'] ?? 0));

        $reasons = [];
        // Pace gap (max 50): where progress should be by now vs where it is.
        $expected = min(100.0, $enrolledDays / $targetDays * 100);
        $paceGap = max(0.0, $expected - $progress);
        $score = $paceGap * 0.5;
        if ($paceGap >= 20) {
            $reasons[] = sprintf('Behind pace: %d%% done, ~%d%% expected by day %d of %d',
                (int) $progress, (int) round($expected), (int) $enrolledDays, (int) $targetDays);
        }
        // Inactivity (max 30): full weight at 14+ silent days; never
        // started counts as inactive since enrolment.
        $silentDays = $inactive === null ? $enrolledDays : max(0.0, (float) $inactive);
        $score += min(30.0, $silentDays / 14 * 30);
        if ($silentDays >= 7) {
            $reasons[] = $inactive === null
                ? sprintf('Never started (%d days since enrolment)', (int) $enrolledDays)
                : sprintf('No activity for %d days', (int) $silentDays);
        }
        // Repeated quiz failure (max 20) signals stuck, not just slow.
        $score += min(20.0, $failed * 10.0);
        if ($failed > 0) {
            $reasons[] = sprintf('%d failed quiz attempt%s', $failed, $failed === 1 ? '' : 's');
        }
        if ($reasons === []) {
            $reasons[] = 'On pace and recently active';
        }

        $score = (int) round(min(100.0, $score));
        $level = $score >= 70 ? 'critical' : ($score >= 45 ? 'high'
            : ($score >= 25 ? 'medium' : 'low'));

        return ['risk_score' => $score, 'level' => $level,
                'expected_progress_percent' => (int) round($expected),
                'reasons' => $reasons];
    }

    /** Learners needing attention (medium+), riskiest first. */
    public function atRiskLearners(array $learners): array
    {
        $flagged = [];
        foreach ($learners as $learner) {
            $risk = $this->completionRisk($learner);
            if (in_array($risk['level'], ['medium', 'high', 'critical'], true)) {
                $flagged[] = array_merge($learner, $risk);
            }
        }
        usort($flagged, fn ($a, $b) => $b['risk_score'] <=> $a['risk_score']);
        return $flagged;
    }

    /**
     * Quiz insights from graded attempts + per-question answers.
     *
     * $attempts: rows with status (AttemptStatus value) and score (nullable).
     * $answers:  rows with question_id, prompt (optional), is_correct.
     * In-progress/locked attempts are reported but excluded from pass rate
     * and question difficulty — only graded work counts.
     */
    public function quizInsights(array $attempts, array $answers, int $hardestLimit = 5): array
    {
        $passed = $failed = $locked = $inProgress = 0;
        $scores = [];
        foreach ($attempts as $attempt) {
            switch ($attempt['status'] ?? null) {
                case AttemptStatus::Passed->value:
                    $passed++;
                    if (isset($attempt['score'])) { $scores[] = (float) $attempt['score']; }
                    break;
                case AttemptStatus::Failed->value:
                    $failed++;
                    if (isset($attempt['score'])) { $scores[] = (float) $attempt['score']; }
                    break;
                case AttemptStatus::Locked->value:
                    $locked++;
                    break;
                default:
                    $inProgress++;
            }
        }
        $graded = $passed + $failed;

        $byQuestion = [];
        foreach ($answers as $answer) {
            $id = $answer['question_id'];
            $byQuestion[$id] ??= ['question_id' => $id,
                'prompt' => $answer['prompt'] ?? null, 'answers' => 0, 'correct' => 0];
            $byQuestion[$id]['answers']++;
            $byQuestion[$id]['correct'] += ! empty($answer['is_correct']) ? 1 : 0;
        }
        $questions = array_values(array_map(function ($q) {
            $q['correct_rate_pct'] = $q['answers']
                ? round(100 * $q['correct'] / $q['answers'], 1) : null;
            // Flag thin evidence instead of pretending precision.
            $q['low_sample'] = $q['answers'] < 5;
            return $q;
        }, $byQuestion));
        $hardest = $questions;
        // Adequately-sampled questions rank first: one wrong answer must
        // not crown a brand-new question "hardest" over real evidence.
        usort($hardest, fn ($a, $b) => ($a['low_sample'] <=> $b['low_sample'])
            ?: ($a['correct_rate_pct'] <=> $b['correct_rate_pct'])
            ?: ($b['answers'] <=> $a['answers']));

        return [
            'attempts' => count($attempts), 'graded_attempts' => $graded,
            'passed' => $passed, 'failed' => $failed,
            'locked' => $locked, 'in_progress' => $inProgress,
            // null (not 0%) when nothing is graded yet — no fake precision.
            'pass_rate_pct' => $graded ? round(100 * $passed / $graded, 1) : null,
            'average_score' => $scores ? round(array_sum($scores) / count($scores), 1) : null,
            'hardest_questions' => array_slice($hardest, 0, max(0, $hardestLimit)),
            'questions_analysed' => count($questions),
        ];
    }

    /**
     * What to do next under sequential unlocking.
     *
     * $lessons: curriculum-ordered rows with id, title, status
     * (ProgressStatus value). Returns the first available/in-progress
     * lesson, or — when all are complete — the quiz/certification step.
     * Locked lessons are never recommended.
     */
    public function nextLessonRecommendation(array $lessons, bool $hasUnpassedQuiz = false): array
    {
        $total = count($lessons);
        $completed = 0;
        $next = null;
        $nextIndex = null;
        foreach ($lessons as $i => $lesson) {
            $status = $lesson['status'] ?? ProgressStatus::Locked->value;
            if ($status === ProgressStatus::Completed->value) {
                $completed++;
            } elseif ($next === null && in_array($status, [
                    ProgressStatus::Available->value,
                    ProgressStatus::InProgress->value], true)) {
                $next = $lesson;
                $nextIndex = $i;
            }
        }
        $base = ['total_lessons' => $total, 'completed_lessons' => $completed,
                 'remaining_lessons' => $total - $completed,
                 'progress_percent' => $total ? (int) round($completed / $total * 100) : 0];

        if ($total === 0) {
            return array_merge($base, ['type' => 'none', 'lesson' => null,
                'message' => 'This course has no lessons yet.']);
        }
        if ($next !== null) {
            $after = $lessons[$nextIndex + 1] ?? null;
            return array_merge($base, [
                'type' => 'lesson',
                'lesson' => ['id' => $next['id'], 'title' => $next['title'] ?? null,
                             'position' => $nextIndex + 1],
                'unlocks_next' => $after
                    ? ['id' => $after['id'], 'title' => $after['title'] ?? null] : null,
                'message' => sprintf('Continue with lesson %d of %d: %s%s',
                    $nextIndex + 1, $total, $next['title'] ?? 'next lesson',
                    $after ? ' — completing it unlocks the next lesson.' : ' — the final lesson.'),
            ]);
        }
        if ($completed === $total) {
            return array_merge($base, [
                'type' => $hasUnpassedQuiz ? 'quiz' : 'certification', 'lesson' => null,
                'unlocks_next' => null,
                'message' => $hasUnpassedQuiz
                    ? 'All lessons complete — pass the course quiz to earn your certificate.'
                    : 'All lessons complete — claim your certificate.',
            ]);
        }
        // Inconsistent state (nothing available, not all complete): say so
        // honestly rather than recommending a locked lesson.
        return array_merge($base, ['type' => 'blocked', 'lesson' => null,
            'unlocks_next' => null,
            'message' => 'No lesson is currently unlocked — ask your trainer to check your progress.']);
    }

    // --- Eloquent adapters: gather rows, rules above decide ---

    public function courseAnalytics(Course $course, ?CarbonInterface $now = null): array
    {
        $now ??= now();
        $progress = app(ProgressService::class);
        $learners = [];
        foreach ($course->enrollments()->with(['user', 'lessonProgress', 'quizAttempts'])->get()
                 as $enrollment) {
            $learners[] = $this->learnerRow($enrollment, $progress, $now);
        }
        $atRisk = $this->atRiskLearners($learners);
        $quizzes = [];
        foreach ($course->quizzes as $quiz) {
            $quizzes[] = array_merge(
                ['quiz_id' => $quiz->id, 'title' => $quiz->title],
                $this->quizInsightsFor($quiz));
        }
        return [
            'course' => ['id' => $course->id, 'title' => $course->title],
            'learners' => count($learners),
            'at_risk_count' => count($atRisk),
            'at_risk_learners' => $atRisk,
            'average_progress_percent' => $learners
                ? round(array_sum(array_column($learners, 'progress_percent'))
                        / count($learners), 1) : null,
            'quizzes' => $quizzes,
        ];
    }

    public function quizInsightsFor(Quiz $quiz): array
    {
        $attempts = $quiz->attempts()->get()
            ->map(fn ($a) => ['status' => $a->status->value, 'score' => $a->score])->all();
        $answers = $quiz->attempts()->with('answers.question')->get()
            ->flatMap(fn ($a) => $a->answers->map(fn ($ans) => [
                'question_id' => $ans->question_id,
                'prompt' => $ans->question?->prompt,
                'is_correct' => (bool) $ans->is_correct,
            ]))->all();
        return $this->quizInsights($attempts, $answers);
    }

    public function nextLessonFor(Enrollment $enrollment): array
    {
        $statusByLesson = $enrollment->lessonProgress()
            ->pluck('status', 'lesson_id')
            ->map(fn ($s) => $s instanceof ProgressStatus ? $s->value : $s);
        $lessons = $enrollment->course->orderedLessons()->map(fn ($lesson) => [
            'id' => $lesson->id, 'title' => $lesson->title,
            // First lesson is available even before progress rows exist;
            // ProgressService remains the authority on actual access.
            'status' => $statusByLesson[$lesson->id] ?? ProgressStatus::Locked->value,
        ])->all();
        if ($lessons !== [] && ! $statusByLesson->has($lessons[0]['id'])) {
            $lessons[0]['status'] = ProgressStatus::Available->value;
        }
        $hasUnpassedQuiz = $enrollment->course->quizzes->contains(
            fn ($quiz) => ! $quiz->attempts()
                ->where('user_id', $enrollment->user_id)
                ->where('status', AttemptStatus::Passed)->exists());
        return $this->nextLessonRecommendation($lessons, $hasUnpassedQuiz);
    }

    private function learnerRow(Enrollment $enrollment, ProgressService $progress,
                                CarbonInterface $now): array
    {
        $lastActivity = $enrollment->lessonProgress
            ->map(fn ($p) => $p->completed_at ?? $p->updated_at)
            ->filter()->max();
        return [
            'enrollment_id' => $enrollment->id,
            'user_id' => $enrollment->user_id,
            'name' => $enrollment->user?->name,
            'status' => $enrollment->status->value,
            'progress_percent' => $progress->progressPercent($enrollment),
            'enrolled_days_ago' => $enrollment->enrolled_at
                ? max(0, $enrollment->enrolled_at->diffInDays($now)) : 0,
            'days_since_activity' => $lastActivity
                ? max(0, $lastActivity->diffInDays($now)) : null,
            'failed_quiz_attempts' => $enrollment->quizAttempts
                ->where('status', AttemptStatus::Failed)->count(),
        ];
    }
}
