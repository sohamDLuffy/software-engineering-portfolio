<?php
namespace Tests\Feature;
use App\Enums\AttemptStatus;
use App\Models\Question;
use App\Models\Quiz;
use App\Models\User;
use App\Services\QuizService;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;
class QuizScoringTest extends TestCase
{
    use RefreshDatabase;
    private function quizWithQuestions(int $count = 4): Quiz
    {
        $quiz = Quiz::factory()->create(['passing_score' => 70, 'tab_switch_limit' => 2]);
        foreach (range(1, $count) as $i) {
            Question::factory()->create(['quiz_id' => $quiz->id, 'sort_order' => $i, 'correct_option_index' => 0]);
        }
        return $quiz;
    }
    public function test_scoring_passes_at_or_above_pass_mark(): void
    {
        $quiz = $this->quizWithQuestions();
        $recruit = User::factory()->create();
        $service = app(QuizService::class);
        $attempt = $service->startAttempt($recruit, $quiz);
        $answers = $quiz->questions->mapWithKeys(fn ($q) => [$q->id => 0])->all(); // all correct
        $attempt = $service->submitAttempt($attempt, $answers);
        $this->assertSame(100, $attempt->score);
        $this->assertSame(AttemptStatus::Passed, $attempt->status);
    }
    public function test_unanswered_questions_count_as_incorrect(): void
    {
        $quiz = $this->quizWithQuestions();
        $recruit = User::factory()->create();
        $service = app(QuizService::class);
        $attempt = $service->startAttempt($recruit, $quiz);
        $first = $quiz->questions->first();
        $attempt = $service->submitAttempt($attempt, [$first->id => 0]); // 1/4 = 25%
        $this->assertSame(25, $attempt->score);
        $this->assertSame(AttemptStatus::Failed, $attempt->status);
    }
    public function test_attempt_locks_after_tab_switch_limit_is_exceeded(): void
    {
        $quiz = $this->quizWithQuestions();
        $recruit = User::factory()->create();
        $service = app(QuizService::class);
        $attempt = $service->startAttempt($recruit, $quiz);
        $service->recordTabSwitch($recruit, $attempt);
        $service->recordTabSwitch($recruit, $attempt);
        $this->assertSame(AttemptStatus::InProgress, $attempt->fresh()->status);
        $service->recordTabSwitch($recruit, $attempt); // 3rd switch > limit of 2
        $this->assertSame(AttemptStatus::Locked, $attempt->fresh()->status);
        $this->assertDatabaseCount('tab_switch_events', 3);
    }
}
