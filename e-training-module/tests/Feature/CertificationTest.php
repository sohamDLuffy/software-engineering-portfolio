<?php
namespace Tests\Feature;
use App\Enums\EnrollmentStatus;
use App\Models\Course;
use App\Models\Lesson;
use App\Models\Module;
use App\Models\Question;
use App\Models\Quiz;
use App\Models\User;
use App\Services\CertificationService;
use App\Services\ProgressService;
use App\Services\QuizService;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;
class CertificationTest extends TestCase
{
    use RefreshDatabase;
    public function test_certificate_requires_all_lessons_and_a_passed_quiz(): void
    {
        $course = Course::factory()->create();
        $module = Module::factory()->create(['course_id' => $course->id, 'sort_order' => 1]);
        $lesson = Lesson::factory()->create(['module_id' => $module->id, 'sort_order' => 1]);
        $quiz = Quiz::factory()->create(['course_id' => $course->id]);
        $question = Question::factory()->create(['quiz_id' => $quiz->id, 'correct_option_index' => 1]);
        $recruit = User::factory()->create();
        $progress = app(ProgressService::class);
        $certs = app(CertificationService::class);
        $enrollment = $progress->enroll($recruit, $course);

        $this->assertFalse($certs->isEligible($enrollment));
        $progress->markLessonComplete($enrollment, $lesson);
        $this->assertFalse($certs->isEligible($enrollment), 'Quiz not passed yet.');

        $attempt = app(QuizService::class)->startAttempt($recruit, $quiz, $enrollment);
        app(QuizService::class)->submitAttempt($attempt, [$question->id => 1]);
        $this->assertTrue($certs->isEligible($enrollment->fresh()));

        $certificate = $certs->issueCertificate($enrollment->fresh());
        $this->assertMatchesRegularExpression('/^ET-\d{4}-[A-Z0-9]{8}$/', $certificate->certificate_number);
        $this->assertSame(EnrollmentStatus::Certified, $enrollment->fresh()->status);
        // Idempotent: issuing again returns the same certificate.
        $this->assertSame($certificate->id, $certs->issueCertificate($enrollment->fresh())->id);
    }
}
