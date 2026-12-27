<?php
namespace Tests\Feature;
use App\Enums\ProgressStatus;
use App\Models\Course;
use App\Models\Lesson;
use App\Models\LessonProgress;
use App\Models\Module;
use App\Models\User;
use App\Services\ProgressService;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;
class SequentialLockingTest extends TestCase
{
    use RefreshDatabase;
    private function courseWithThreeLessons(): array
    {
        $course = Course::factory()->create();
        $module = Module::factory()->create(['course_id' => $course->id, 'sort_order' => 1]);
        $lessons = collect([1,2,3])->map(fn ($i) => Lesson::factory()->create([
            'module_id' => $module->id, 'sort_order' => $i, 'title' => "Lesson {$i}"]));
        return [$course, $lessons];
    }
    public function test_only_first_lesson_is_unlocked_on_enrolment(): void
    {
        [$course, $lessons] = $this->courseWithThreeLessons();
        $recruit = User::factory()->create();
        $enrollment = app(ProgressService::class)->enroll($recruit, $course);
        $this->assertSame(ProgressStatus::Available,
            LessonProgress::where('enrollment_id', $enrollment->id)->where('lesson_id', $lessons[0]->id)->first()->status);
        $this->assertSame(ProgressStatus::Locked,
            LessonProgress::where('enrollment_id', $enrollment->id)->where('lesson_id', $lessons[1]->id)->first()->status);
        $this->actingAs($recruit)->get(route('lessons.show', $lessons[1]))->assertForbidden();
        $this->actingAs($recruit)->get(route('lessons.show', $lessons[0]))->assertOk();
    }
    public function test_completing_a_lesson_unlocks_exactly_the_next_one(): void
    {
        [$course, $lessons] = $this->courseWithThreeLessons();
        $recruit = User::factory()->create();
        $progress = app(ProgressService::class);
        $enrollment = $progress->enroll($recruit, $course);
        $progress->markLessonComplete($enrollment, $lessons[0]);
        $this->assertTrue($progress->canAccessLesson($enrollment, $lessons[1]));
        $this->assertFalse($progress->canAccessLesson($enrollment, $lessons[2]));
        $this->assertSame(33, $progress->progressPercent($enrollment));
    }
    public function test_cannot_complete_a_locked_lesson_out_of_order(): void
    {
        [$course, $lessons] = $this->courseWithThreeLessons();
        $recruit = User::factory()->create();
        $progress = app(ProgressService::class);
        $enrollment = $progress->enroll($recruit, $course);
        $this->expectException(\RuntimeException::class);
        $progress->markLessonComplete($enrollment, $lessons[2]);
    }
}
