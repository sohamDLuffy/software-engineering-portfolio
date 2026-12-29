<?php
namespace Tests\Unit;
use App\Services\AnalyticsService;
use PHPUnit\Framework\TestCase;

/**
 * Pure-logic tests: no Laravel app or database needed, so these run
 * anywhere PHPUnit + the autoloader exist.
 */
class AnalyticsServiceTest extends TestCase
{
    private AnalyticsService $analytics;

    protected function setUp(): void
    {
        $this->analytics = new AnalyticsService();
    }

    public function test_on_pace_active_learner_is_low_risk(): void
    {
        $risk = $this->analytics->completionRisk([
            'progress_percent' => 50, 'enrolled_days_ago' => 15,
            'days_since_activity' => 1, 'failed_quiz_attempts' => 0,
            'status' => 'in_progress', 'target_days' => 30,
        ]);
        $this->assertSame('low', $risk['level']);
        $this->assertLessThan(25, $risk['risk_score']);
    }

    public function test_stalled_learner_is_critical_with_reasons(): void
    {
        $risk = $this->analytics->completionRisk([
            'progress_percent' => 10, 'enrolled_days_ago' => 28,
            'days_since_activity' => 20, 'failed_quiz_attempts' => 2,
            'status' => 'in_progress', 'target_days' => 30,
        ]);
        $this->assertSame('critical', $risk['level']);
        $this->assertGreaterThanOrEqual(70, $risk['risk_score']);
        $this->assertNotEmpty($risk['reasons']); // explainable, not a bare number
    }

    public function test_never_started_and_completed_learners(): void
    {
        $never = $this->analytics->completionRisk([
            'progress_percent' => 0, 'enrolled_days_ago' => 14,
            'days_since_activity' => null, 'failed_quiz_attempts' => 0,
            'status' => 'enrolled',
        ]);
        $this->assertContains($never['level'], ['high', 'critical']);
        $this->assertStringContainsString('Never started', implode(' ', $never['reasons']));

        $done = $this->analytics->completionRisk([
            'progress_percent' => 100, 'enrolled_days_ago' => 90,
            'days_since_activity' => 60, 'failed_quiz_attempts' => 3,
            'status' => 'certified',
        ]);
        $this->assertSame(0, $done['risk_score']);
        $this->assertSame('complete', $done['level']);
    }

    public function test_at_risk_learners_sorted_riskiest_first(): void
    {
        $learners = [
            ['name' => 'Fine', 'progress_percent' => 60, 'enrolled_days_ago' => 15,
             'days_since_activity' => 0, 'failed_quiz_attempts' => 0, 'status' => 'in_progress'],
            ['name' => 'Stuck', 'progress_percent' => 5, 'enrolled_days_ago' => 29,
             'days_since_activity' => 25, 'failed_quiz_attempts' => 2, 'status' => 'in_progress'],
            ['name' => 'Slipping', 'progress_percent' => 30, 'enrolled_days_ago' => 20,
             'days_since_activity' => 8, 'failed_quiz_attempts' => 0, 'status' => 'in_progress'],
        ];
        $flagged = $this->analytics->atRiskLearners($learners);
        $this->assertSame('Stuck', $flagged[0]['name']);
        $this->assertNotContains('Fine', array_column($flagged, 'name'));
    }

    public function test_quiz_insights_pass_rate_and_hardest_question(): void
    {
        $attempts = [
            ['status' => 'passed', 'score' => 90], ['status' => 'passed', 'score' => 80],
            ['status' => 'failed', 'score' => 40], ['status' => 'locked', 'score' => null],
            ['status' => 'in_progress', 'score' => null],
        ];
        $answers = [];
        foreach (range(1, 10) as $i) { // Q1 easy: 9/10 correct
            $answers[] = ['question_id' => 1, 'prompt' => 'Easy?', 'is_correct' => $i <= 9];
        }
        foreach (range(1, 10) as $i) { // Q2 hard: 2/10 correct
            $answers[] = ['question_id' => 2, 'prompt' => 'Hard?', 'is_correct' => $i <= 2];
        }
        $answers[] = ['question_id' => 3, 'prompt' => 'New?', 'is_correct' => false];

        $insights = $this->analytics->quizInsights($attempts, $answers);
        $this->assertSame(3, $insights['graded_attempts']); // locked/in-progress excluded
        $this->assertEqualsWithDelta(66.7, $insights['pass_rate_pct'], 0.1);
        $this->assertSame(2, $insights['hardest_questions'][0]['question_id']);
        $this->assertEqualsWithDelta(20.0, $insights['hardest_questions'][0]['correct_rate_pct'], 0.1);
        $q3 = null;
        foreach ($insights['hardest_questions'] as $q) {
            if ($q['question_id'] === 3) { $q3 = $q; }
        }
        $this->assertTrue($q3['low_sample']); // thin evidence is flagged
    }

    public function test_quiz_insights_with_no_graded_attempts_is_honest(): void
    {
        $insights = $this->analytics->quizInsights(
            [['status' => 'in_progress', 'score' => null]], []);
        $this->assertNull($insights['pass_rate_pct']); // not a fake 0%
        $this->assertNull($insights['average_score']);
        $this->assertSame([], $insights['hardest_questions']);
    }

    public function test_next_lesson_respects_sequential_unlocking(): void
    {
        $lessons = [
            ['id' => 1, 'title' => 'Welcome', 'status' => 'completed'],
            ['id' => 2, 'title' => 'Tools', 'status' => 'available'],
            ['id' => 3, 'title' => 'Deep dive', 'status' => 'locked'],
        ];
        $next = $this->analytics->nextLessonRecommendation($lessons);
        $this->assertSame('lesson', $next['type']);
        $this->assertSame(2, $next['lesson']['id']); // never the locked lesson
        $this->assertSame(3, $next['unlocks_next']['id']);
        $this->assertSame(33, $next['progress_percent']);
    }

    public function test_next_step_after_all_lessons_is_quiz_then_certificate(): void
    {
        $lessons = [['id' => 1, 'title' => 'Only', 'status' => 'completed']];
        $this->assertSame('quiz',
            $this->analytics->nextLessonRecommendation($lessons, true)['type']);
        $this->assertSame('certification',
            $this->analytics->nextLessonRecommendation($lessons, false)['type']);
        $this->assertSame('none',
            $this->analytics->nextLessonRecommendation([])['type']);
    }

    public function test_blocked_state_never_recommends_a_locked_lesson(): void
    {
        $lessons = [
            ['id' => 1, 'title' => 'A', 'status' => 'locked'],
            ['id' => 2, 'title' => 'B', 'status' => 'locked'],
        ];
        $next = $this->analytics->nextLessonRecommendation($lessons);
        $this->assertSame('blocked', $next['type']);
        $this->assertNull($next['lesson']);
    }
}
