<?php
namespace App\Services;
use App\Enums\AttemptStatus;
use App\Enums\EnrollmentStatus;
use App\Models\AuditLog;
use App\Models\Certificate;
use App\Models\Enrollment;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Str;
use RuntimeException;

/**
 * Certification workflow: a certificate is issued only when every lesson
 * is complete AND (where the course has quizzes) the recruit has a passed
 * attempt for each quiz. Issuing is idempotent per enrollment.
 */
class CertificationService
{
    public function __construct(private ProgressService $progress) {}

    public function isEligible(Enrollment $enrollment): bool
    {
        if (! $this->progress->allLessonsCompleted($enrollment)) {
            return false;
        }
        foreach ($enrollment->course->quizzes as $quiz) {
            $passed = $quiz->attempts()
                ->where('user_id', $enrollment->user_id)
                ->where('status', AttemptStatus::Passed)
                ->exists();
            if (! $passed) {
                return false;
            }
        }
        return true;
    }

    /** Human-readable reasons eligibility fails (for dashboards/support). */
    public function missingRequirements(Enrollment $enrollment): array
    {
        $missing = [];
        if (! $this->progress->allLessonsCompleted($enrollment)) {
            $missing[] = 'Complete all lessons ('.$this->progress->progressPercent($enrollment).'% done).';
        }
        foreach ($enrollment->course->quizzes as $quiz) {
            if (! $quiz->attempts()->where('user_id', $enrollment->user_id)
                    ->where('status', AttemptStatus::Passed)->exists()) {
                $missing[] = 'Pass the quiz: '.$quiz->title;
            }
        }
        return $missing;
    }

    public function issueCertificate(Enrollment $enrollment): Certificate
    {
        // Transaction + row lock: concurrent claims (double-click, quiz
        // auto-issue racing a manual claim) must not both pass the
        // existing-certificate check and issue duplicates. Note the
        // (enrollment_id, revoked_at) unique index alone cannot enforce
        // this, because NULL revoked_at values are distinct in MySQL/SQLite.
        return DB::transaction(function () use ($enrollment) {
            $enrollment = Enrollment::whereKey($enrollment->id)->lockForUpdate()->firstOrFail();
            $existing = $enrollment->certificate()->whereNull('revoked_at')->first();
            if ($existing) {
                return $existing; // idempotent: never issue duplicates
            }
            if (! $this->isEligible($enrollment)) {
                throw new RuntimeException('Recruit is not yet eligible for certification.');
            }
            $certificate = Certificate::create([
                'user_id' => $enrollment->user_id,
                'course_id' => $enrollment->course_id,
                'enrollment_id' => $enrollment->id,
                'certificate_number' => $this->generateNumber(),
                'issued_at' => now(),
            ]);
            $enrollment->update(['status' => EnrollmentStatus::Certified]);
            AuditLog::record($enrollment->user, 'certificate.issued', $certificate);
            return $certificate;
        });
    }

    public function generateNumber(): string
    {
        $prefix = config('etraining.certificate_prefix', 'ET');
        do {
            $number = $prefix.'-'.now()->format('Y').'-'.Str::upper(Str::random(8));
        } while (Certificate::where('certificate_number', $number)->exists());
        return $number;
    }
}
