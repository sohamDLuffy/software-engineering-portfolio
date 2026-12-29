<?php
namespace Tests\Feature;
use App\Models\Course;
use App\Models\Enrollment;
use App\Models\Lesson;
use App\Models\Module;
use App\Models\Quiz;
use App\Models\User;
use App\Services\ProgressService;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Laravel\Sanctum\Sanctum;
use Tests\TestCase;

class AnalyticsApiTest extends TestCase
{
    use RefreshDatabase;

    private function courseWithLessons(User $trainer): Course
    {
        $course = Course::factory()->create(['created_by' => $trainer->id]);
        $module = Module::factory()->create(['course_id' => $course->id, 'sort_order' => 1]);
        foreach (['Welcome', 'Tools'] as $i => $title) {
            Lesson::factory()->create(['module_id' => $module->id,
                'title' => $title, 'sort_order' => $i + 1]);
        }
        return $course;
    }

    public function test_trainer_sees_own_course_analytics_others_do_not(): void
    {
        $trainer = User::factory()->trainer()->create();
        $otherTrainer = User::factory()->trainer()->create();
        $course = $this->courseWithLessons($trainer);
        $recruit = User::factory()->create();
        Enrollment::factory()->create(['user_id' => $recruit->id,
            'course_id' => $course->id, 'enrolled_at' => now()->subDays(25)]);

        Sanctum::actingAs($trainer);
        $this->getJson(route('api.courses.analytics', $course))
            ->assertOk()
            ->assertJsonPath('learners', 1)
            ->assertJsonPath('at_risk_count', 1); // enrolled 25d, never started

        Sanctum::actingAs($otherTrainer);
        $this->getJson(route('api.courses.analytics', $course))->assertForbidden();

        Sanctum::actingAs($recruit);
        $this->getJson(route('api.courses.analytics', $course))->assertForbidden();
    }

    public function test_recruit_next_lesson_follows_sequential_unlocking(): void
    {
        $trainer = User::factory()->trainer()->create();
        $course = $this->courseWithLessons($trainer);
        $recruit = User::factory()->create();
        $enrollment = app(ProgressService::class)->enroll($recruit, $course);

        Sanctum::actingAs($recruit);
        $this->getJson(route('api.courses.next-lesson', $course))
            ->assertOk()
            ->assertJsonPath('type', 'lesson')
            ->assertJsonPath('lesson.title', 'Welcome')
            ->assertJsonPath('unlocks_next.title', 'Tools');

        $first = $course->orderedLessons()->first();
        app(ProgressService::class)->markLessonComplete($enrollment, $first);
        $this->getJson(route('api.courses.next-lesson', $course))
            ->assertOk()
            ->assertJsonPath('lesson.title', 'Tools')
            ->assertJsonPath('progress_percent', 50);
    }

    public function test_quiz_insights_endpoint_is_trainer_or_admin_only(): void
    {
        $trainer = User::factory()->trainer()->create();
        $course = $this->courseWithLessons($trainer);
        $quiz = Quiz::factory()->create(['course_id' => $course->id]);

        Sanctum::actingAs($trainer);
        $this->getJson(route('api.quizzes.insights', $quiz))
            ->assertOk()->assertJsonPath('pass_rate_pct', null);

        Sanctum::actingAs(User::factory()->create());
        $this->getJson(route('api.quizzes.insights', $quiz))->assertForbidden();
    }

    public function test_dashboards_render_analytics_panels(): void
    {
        $trainer = User::factory()->trainer()->create();
        $course = $this->courseWithLessons($trainer);
        $recruit = User::factory()->create();
        app(ProgressService::class)->enroll($recruit, $course);

        $this->actingAs($trainer)->get(route('trainer.dashboard'))
            ->assertOk()->assertSee('Learners who need attention');
        $this->actingAs($recruit)->get(route('recruit.dashboard'))
            ->assertOk()->assertSee('Next step:');
    }
}
