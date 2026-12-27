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
        $used = QuizAttempt::where('quiz_id', $quiz->id)->where('user_id', $user->id)
            ->whereIn('status', [AttemptStatus::Passed, AttemptStatus::Failed, AttemptStatus::Locked])
            ->count();
        if ($quiz->max_attempts !== null && $used >= $quiz->max_attempts) {
            throw new RuntimeException('Maximum quiz attempts reached.');
        }
        // Resume an open attempt instead of creating a parallel one.
        $open = QuizAttempt::where('quiz_id', $quiz->id)->where('user_id', $user->id)
            ->where('status', AttemptStatus::InProgress)->first();
        if ($open) {
            return $open;
        }
        $ids = $quiz->questions()->pluck('id')->all();
        $order = $quiz->randomise_questions ? $this->shuffled($ids) : $ids;

        return QuizAttempt::create([
            'quiz_id' => $quiz->id, 'user_id' => $user->id,
            'enrollment_id' => $enrollment?->id,
            'status' => AttemptStatus::InProgress,
            'question_order' => $order, 'started_at' => now(),
        ]);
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
        if ($attempt->status === AttemptStatus::Locked) {
            throw new RuntimeException('Attempt is locked after repeated tab switches.');
        }
        if ($attempt->status !== AttemptStatus::InProgress) {
            throw new RuntimeException('Attempt has already been submitted.');
        }
        return DB::transaction(function () use ($attempt, $answers) {
            $questions = $attempt->quiz->questions()->get();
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
            $total = max($questions->count(), 1);
            $score = (int) round($correct / $total * 100);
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
     */
    public function recordTabSwitch(User $user, ?QuizAttempt $attempt, string $eventType = 'visibility_hidden'): TabSwitchEvent
    {
        $event = TabSwitchEvent::create([
            'user_id' => $user->id,
            'quiz_attempt_id' => $attempt?->id,
            'event_type' => $eventType,
            'occurred_at' => now(),
        ]);
        if ($attempt && $attempt->status === AttemptStatus::InProgress) {
            $attempt->increment('tab_switch_count');
            $limit = $attempt->quiz->tab_switch_limit ?? config('etraining.tab_switch_limit', 3);
            if ($attempt->fresh()->tab_switch_count > $limit) {
                $attempt->update(['status' => AttemptStatus::Locked, 'submitted_at' => now()]);
                AuditLog::record($user, 'quiz.locked_tab_switch', $attempt,
                    ['tab_switch_count' => $attempt->tab_switch_count]);
            }
        }
        return $event;
    }
}
