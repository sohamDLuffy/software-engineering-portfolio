<?php
namespace Tests\Feature;
use App\Enums\ProgressStatus;
use App\Models\Certificate;
use App\Models\Course;
use App\Models\Lesson;
use App\Models\LessonProgress;
use App\Models\Module;
use App\Models\Question;
use App\Models\Quiz;
use App\Models\User;
use App\Services\ProgressService;
use App\Services\QuizService;
use Illuminate\Database\QueryException;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Storage;
use Tests\TestCase;

/** Regression tests for logic bugs found in the 2026-12-27 audit. */
class LogicRegressionTest extends TestCase
{
    use RefreshDatabase;

    private function courseWithLessons(int $count): array
    {
        $course = Course::factory()->create();
        $module = Module::factory()->create(['course_id' => $course->id, 'sort_order' => 1]);
        $lessons = collect(range(1, $count))->map(fn ($i) => Lesson::factory()->create([
            'module_id' => $module->id, 'sort_order' => $i, 'title' => "Lesson {$i}"]));
        return [$course, $lessons];
    }

    public function test_lesson_from_another_course_is_not_accessible_or_completable(): void
    {
        [$course] = $this->courseWithLessons(2);
        [, $foreignLessons] = $this->courseWithLessons(1);
        $recruit = User::factory()->create();
        $progress = app(ProgressService::class);
        $enrollment = $progress->enroll($recruit, $course);

        // Previously a foreign lesson looked like the always-open first lesson.
        $this->assertFalse($progress->canAccessLesson($enrollment, $foreignLessons[0]));
        try {
            $progress->markLessonComplete($enrollment, $foreignLessons[0]);
            $this->fail('Completing a foreign lesson should throw.');
        } catch (\RuntimeException $e) {
            $this->assertStringContainsString('locked', $e->getMessage());
        }
        // A stale foreign progress row must not inflate progress/certification.
        LessonProgress::create([
            'enrollment_id' => $enrollment->id, 'lesson_id' => $foreignLessons[0]->id,
            'user_id' => $recruit->id, 'status' => ProgressStatus::Completed,
            'completed_at' => now(),
        ]);
        $this->assertSame(0, $progress->progressPercent($enrollment));
        $this->assertFalse($progress->allLessonsCompleted($enrollment));
    }

    public function test_all_earlier_lessons_must_be_complete_not_just_the_previous(): void
    {
        [$course, $lessons] = $this->courseWithLessons(3);
        $recruit = User::factory()->create();
        $progress = app(ProgressService::class);
        $enrollment = $progress->enroll($recruit, $course);
        // Inconsistent data: lesson 2 complete, lesson 1 not.
        LessonProgress::where('enrollment_id', $enrollment->id)
            ->where('lesson_id', $lessons[1]->id)
            ->update(['status' => ProgressStatus::Completed, 'completed_at' => now()]);
        $this->assertFalse($progress->canAccessLesson($enrollment, $lessons[2]));
    }

    public function test_grading_uses_persisted_question_order_not_later_questions(): void
    {
        $quiz = Quiz::factory()->create(['passing_score' => 70]);
        $questions = collect(range(1, 2))->map(fn ($i) => Question::factory()->create([
            'quiz_id' => $quiz->id, 'sort_order' => $i, 'correct_option_index' => 0]));
        $recruit = User::factory()->create();
        $service = app(QuizService::class);
        $attempt = $service->startAttempt($recruit, $quiz);
        // Question added after the attempt started was never shown.
        Question::factory()->create(['quiz_id' => $quiz->id, 'sort_order' => 3, 'correct_option_index' => 0]);
        $answers = $questions->mapWithKeys(fn ($q) => [$q->id => 0])->all();
        $attempt = $service->submitAttempt($attempt, $answers);
        $this->assertSame(100, $attempt->score);
        $this->assertDatabaseCount('quiz_answers', 2);
    }

    public function test_empty_quiz_cannot_start_an_attempt(): void
    {
        $quiz = Quiz::factory()->create();
        $this->expectException(\RuntimeException::class);
        app(QuizService::class)->startAttempt(User::factory()->create(), $quiz);
    }

    public function test_double_submit_is_rejected(): void
    {
        $quiz = Quiz::factory()->create();
        $question = Question::factory()->create(['quiz_id' => $quiz->id, 'correct_option_index' => 0]);
        $service = app(QuizService::class);
        $attempt = $service->startAttempt(User::factory()->create(), $quiz);
        $service->submitAttempt($attempt, [$question->id => 0]);
        $this->expectException(\RuntimeException::class);
        $service->submitAttempt($attempt->fresh(), [$question->id => 0]);
    }

    public function test_start_attempt_rejects_mismatched_enrollment(): void
    {
        [$courseA] = $this->courseWithLessons(1);
        [$courseB] = $this->courseWithLessons(1);
        $quiz = Quiz::factory()->create(['course_id' => $courseA->id]);
        Question::factory()->create(['quiz_id' => $quiz->id]);
        $recruit = User::factory()->create();
        $enrollmentB = app(ProgressService::class)->enroll($recruit, $courseB);
        $this->expectException(\RuntimeException::class);
        app(QuizService::class)->startAttempt($recruit, $quiz, $enrollmentB);
    }

    public function test_tab_switch_for_another_users_attempt_is_forbidden(): void
    {
        $quiz = Quiz::factory()->create();
        Question::factory()->create(['quiz_id' => $quiz->id]);
        $owner = User::factory()->create();
        $attempt = app(QuizService::class)->startAttempt($owner, $quiz);
        $other = User::factory()->create();
        $this->actingAs($other)->postJson(route('tab-switch.store'), [
            'quiz_attempt_id' => $attempt->id, 'event_type' => 'visibility_hidden',
        ])->assertForbidden();
        $this->assertSame(0, $attempt->fresh()->tab_switch_count);
    }

    public function test_archived_user_api_token_is_blocked_and_revoked_on_archive(): void
    {
        $admin = User::factory()->admin()->create();
        $recruit = User::factory()->create();
        $token = $recruit->createToken('test')->plainTextToken;
        $this->withToken($token)->getJson('/api/courses')->assertOk();

        $this->actingAs($admin)->post(route('admin.users.archive', $recruit))->assertRedirect();
        $this->assertSame(0, $recruit->tokens()->count());
        // Drop the admin web session so the API calls below authenticate
        // by bearer token only (Sanctum otherwise falls back to the
        // session guard and the archived recruit is never checked).
        $this->flushSession();
        $this->app->make('auth')->forgetGuards();
        $this->withToken($token)->getJson('/api/courses')->assertUnauthorized();

        // Even a token minted after archiving (e.g. by a script) is blocked.
        $lateToken = $recruit->fresh()->createToken('late')->plainTextToken;
        $this->withToken($lateToken)->getJson('/api/courses')->assertForbidden();
    }

    public function test_only_one_active_certificate_per_enrollment_at_db_level(): void
    {
        $recruit = User::factory()->create();
        [$course] = $this->courseWithLessons(1);
        $enrollment = app(ProgressService::class)->enroll($recruit, $course);
        $attrs = ['user_id' => $recruit->id, 'course_id' => $course->id,
                  'enrollment_id' => $enrollment->id];
        Certificate::factory()->create($attrs);
        $this->expectException(QueryException::class);
        Certificate::factory()->create($attrs);
    }

    public function test_quiz_store_defaults_and_module_must_belong_to_course(): void
    {
        $trainer = User::factory()->trainer()->create();
        $course = Course::factory()->create(['created_by' => $trainer->id]);
        // Empty optional fields fall back to DB defaults instead of NULL.
        $this->actingAs($trainer)->post(route('quizzes.store'), [
            'course_id' => $course->id, 'title' => 'Check',
            'passing_score' => '', 'tab_switch_limit' => '',
        ])->assertRedirect();
        $quiz = Quiz::where('title', 'Check')->firstOrFail();
        $this->assertSame(70, $quiz->passing_score);
        $this->assertSame(3, $quiz->tab_switch_limit);

        $otherModule = Module::factory()->create(['sort_order' => 1]);
        $this->actingAs($trainer)->post(route('quizzes.store'), [
            'course_id' => $course->id, 'module_id' => $otherModule->id, 'title' => 'Bad',
        ])->assertSessionHasErrors('module_id');
    }

    public function test_trainer_cannot_add_quiz_to_another_trainers_course(): void
    {
        $owner = User::factory()->trainer()->create();
        $other = User::factory()->trainer()->create();
        $course = Course::factory()->create(['created_by' => $owner->id]);
        $this->actingAs($other)->post(route('quizzes.store'), [
            'course_id' => $course->id, 'title' => 'Nope',
        ])->assertForbidden();
    }

    public function test_course_store_with_empty_passing_score_uses_default(): void
    {
        $trainer = User::factory()->trainer()->create();
        $this->actingAs($trainer)->post(route('courses.store'), [
            'title' => 'New Course', 'slug' => 'new-course', 'passing_score' => '',
        ])->assertRedirect();
        $this->assertSame(70, Course::where('slug', 'new-course')->firstOrFail()->passing_score);
    }

    public function test_media_kind_must_match_file_type(): void
    {
        Storage::fake('public');
        $trainer = User::factory()->trainer()->create();
        // Real 1x1 JPEG bytes (UploadedFile::fake()->image() needs GD).
        $path = tempnam(sys_get_temp_dir(), 'photo').'.jpg';
        file_put_contents($path, base64_decode(
            '/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////'
            .'2wBDAf//////////////////////////////////////////////////////////////////////////////////////wAARCAABAAEDASIAAhEBAxEB'
            .'/8QAFAABAAAAAAAAAAAAAAAAAAAACf/EABQQAQAAAAAAAAAAAAAAAAAAAAD/xAAUAQEAAAAAAAAAAAAAAAAAAAAA/8QAFBEBAAAAAAAAAAAAAAAAAAAAAP'
            .'/aAAwDAQACEQMRAD8AvwH/2Q=='));
        $this->actingAs($trainer)->post(route('trainer.media.store'), [
            'kind' => 'video',
            'file' => new UploadedFile($path, 'photo.jpg', 'image/jpeg', null, true),
        ])->assertSessionHasErrors('file');
    }
}
