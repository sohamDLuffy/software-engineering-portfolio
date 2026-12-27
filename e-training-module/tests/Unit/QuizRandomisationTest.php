<?php
namespace Tests\Unit;
use App\Models\Question;
use App\Models\Quiz;
use App\Models\User;
use App\Services\QuizService;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;
class QuizRandomisationTest extends TestCase
{
    use RefreshDatabase;
    public function test_shuffle_is_a_permutation_of_the_same_ids(): void
    {
        $service = new QuizService();
        $ids = range(1, 20);
        $shuffled = $service->shuffled($ids);
        sort($shuffled);
        $this->assertSame($ids, $shuffled);
    }
    public function test_attempt_persists_a_randomised_question_order(): void
    {
        $quiz = Quiz::factory()->create(['randomise_questions' => true]);
        foreach (range(1, 10) as $i) {
            Question::factory()->create(['quiz_id' => $quiz->id, 'sort_order' => $i]);
        }
        $attempt = app(QuizService::class)->startAttempt(User::factory()->create(), $quiz);
        $this->assertCount(10, $attempt->question_order);
        $this->assertEqualsCanonicalizing(
            $quiz->questions->pluck('id')->all(), $attempt->question_order);
        // Resuming returns the same attempt/order instead of re-rolling.
        $resumed = app(QuizService::class)->startAttempt($attempt->user, $quiz);
        $this->assertSame($attempt->id, $resumed->id);
        $this->assertSame($attempt->question_order, $resumed->question_order);
    }
    public function test_fixed_order_quiz_keeps_curriculum_order(): void
    {
        $quiz = Quiz::factory()->create(['randomise_questions' => false]);
        foreach (range(1, 3) as $i) {
            Question::factory()->create(['quiz_id' => $quiz->id, 'sort_order' => $i]);
        }
        $attempt = app(QuizService::class)->startAttempt(User::factory()->create(), $quiz);
        $this->assertSame($quiz->questions->pluck('id')->all(), $attempt->question_order);
    }
}
