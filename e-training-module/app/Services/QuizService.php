<?php
namespace App\Services;
use App\Enums\AttemptStatus;
use App\Models\AuditLog;
use App\Models\Enrollment;
use App\Models\Quiz;
use App\Models\QuizAnswer;
use App\Models\QuizAttempt;
use App\Models\TabSwitchEvent;
use App\Models\User;
use Illuminate\Support\Facades\DB;
use RuntimeException;

/**
 * Quiz randomisation, scoring and tab-switch enforcement.
 * Question order is shuffled per attempt and persisted on the attempt,
 * so refresh/back-button cannot re-roll an easier order and grading
 * always matches what the recruit actually saw.
 */
class QuizService
{
    public function startAttempt(User $user, Quiz $quiz, ?Enrollment $enrollment = null): QuizAttempt
    {
        if ($user->is_archived) {
            throw new RuntimeException('Archived users cannot start quiz attempts.');
        }
        if ($enrollment !== null
            && ($enrollment->user_id !== $user->id || $enrollment->course_id !== $quiz->course_id)) {
            throw new RuntimeException('Enrollment does not match this user and quiz.');
        }
        return DB::transaction(function () use ($user, $quiz, $enrollment) {
            // Lock the quiz row so concurrent starts cannot both pass the
            // max-attempts / open-attempt checks and create parallel attempts.
            Quiz::whereKey($quiz->id)->lockForUpdate()->first();

            // Resume an open attempt instead of creating a parallel one.
            // This comes before the max-attempts check: resuming does not
            // consume a new attempt.
            $open = QuizAttempt::where('quiz_id', $quiz->id)->where('user_id', $user->id)
                ->where('status', AttemptStatus::InProgress)->first();
            if ($open) {
                return $open;
            }
            $used = QuizAttempt::where('quiz_id', $quiz->id)->where('user_id', $user->id)
                ->whereIn('status', [AttemptStatus::Passed, AttemptStatus::Failed, AttemptStatus::Locked])
                ->count();
            if ($quiz->max_attempts !== null && $used >= $quiz->max_attempts) {
                throw new RuntimeException('Maximum quiz attempts reached.');
            }
            $ids = $quiz->questions()->pluck('id')->all();
            if ($ids === []) {
                // An empty quiz would otherwise consume an attempt and
                // always score 0 on submit.
                throw new RuntimeException('This quiz has no questions yet.');
            }
            $order = $quiz->randomise_questions ? $this->shuffled($ids) : $ids;

            return QuizAttempt::create([
                'quiz_id' => $quiz->id, 'user_id' => $user->id,
                'enrollment_id' => $enrollment?->id,
                'status' => AttemptStatus::InProgress,
                'question_order' => $order, 'started_at' => now(),
            ]);
        });
    }

    /** Fisher-Yates shuffle; injectable randomness keeps unit tests honest. */
    public function shuffled(array $ids): array
    {
        $ids = array_values($ids);
        for ($i = count($ids) - 1; $i > 0; $i--) {
            $j = random_int(0, $i);
            [$ids[$i], $ids[$j]] = [$ids[$j], $ids[$i]];
        }
        return $ids;
    }

    /**
     * Score a submission. $answers maps question_id => selected option index.
     * Unanswered questions count as incorrect. Returns the graded attempt.
     */
    public function submitAttempt(QuizAttempt $attempt, array $answers): QuizAttempt
    {
        return DB::transaction(function () use ($attempt, $answers) {
            // Re-read under lock: two concurrent submits (double-click,
            // retry) must not both grade the same attempt.
            $attempt = QuizAttempt::whereKey($attempt->id)->lockForUpdate()->firstOrFail();
            if ($attempt->status === AttemptStatus::Locked) {
                throw new RuntimeException('Attempt is locked after repeated tab switches.');
            }
            if ($attempt->status !== AttemptStatus::InProgress) {
                throw new RuntimeException('Attempt has already been submitted.');
            }
            // Grade exactly the questions persisted on the attempt — what
            // the recruit saw. Questions added to the quiz after the
            // attempt started are not graded; deleted ones drop out.
            // Legacy attempts without a persisted order fall back to the
            // quiz's current questions.
            $orderIds = array_map('intval', $attempt->question_order ?? []);
            $questions = $orderIds === []
                ? $attempt->quiz->questions()->get()
                : $attempt->quiz->questions()->whereIn('id', $orderIds)->get()
                    ->sortBy(fn ($q) => array_search($q->id, $orderIds, true))->values();
            if ($questions->isEmpty()) {
                throw new RuntimeException('This quiz has no questions to grade.');
            }
            $correct = 0;
            foreach ($questions as $question) {
                $selected = isset($answers[$question->id]) ? (int) $answers[$question->id] : null;
                $isCorrect = $question->isCorrect($selected);
                $correct += $isCorrect ? 1 : 0;
                QuizAnswer::updateOrCreate(
                    ['quiz_attempt_id' => $attempt->id, 'question_id' => $question->id],
                    ['selected_option_index' => $selected, 'is_correct' => $isCorrect],
                );
            }
            $score = (int) round($correct / $questions->count() * 100);
            $attempt->update([
                'score' => $score,
                'status' => $score >= $attempt->quiz->passing_score
                    ? AttemptStatus::Passed : AttemptStatus::Failed,
                'submitted_at' => now(),
            ]);
            AuditLog::record($attempt->user, 'quiz.submitted', $attempt, ['score' => $score]);
            return $attempt->fresh();
        });
    }

    /**
     * Record a tab-switch / window-blur event. Crossing the quiz's limit
     * locks the attempt server-side, so disabling JavaScript or ignoring
     * the warning cannot keep the attempt alive.
     * The limit is the number of switches tolerated: with limit 3 the
     * 4th switch locks the attempt.
     */
    public function recordTabSwitch(User $user, ?QuizAttempt $attempt, string $eventType = 'visibility_hidden'): TabSwitchEvent
    {
        if ($attempt !== null && $attempt->user_id !== $user->id) {
            throw new RuntimeException('Tab-switch event does not belong to this user.');
        }
        return DB::transaction(function () use ($user, $attempt, $eventType) {
            $event = TabSwitchEvent::create([
                'user_id' => $user->id,
                'quiz_attempt_id' => $attempt?->id,
                'event_type' => $eventType,
                'occurred_at' => now(),
            ]);
            if ($attempt) {
                // Re-read under lock so concurrent beacons cannot lose
                // increments or race past the lockout threshold.
                $attempt = QuizAttempt::whereKey($attempt->id)->lockForUpdate()->first();
                if ($attempt && $attempt->status === AttemptStatus::InProgress) {
                    $attempt->increment('tab_switch_count');
                    $limit = $attempt->quiz->tab_switch_limit ?? config('etraining.tab_switch_limit', 3);
                    if ($attempt->tab_switch_count > $limit) {
                        $attempt->update(['status' => AttemptStatus::Locked, 'submitted_at' => now()]);
                        AuditLog::record($user, 'quiz.locked_tab_switch', $attempt,
                            ['tab_switch_count' => $attempt->tab_switch_count]);
                    }
                }
            }
            return $event;
        });
    }
}
