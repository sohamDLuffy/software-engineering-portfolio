<?php
namespace App\Services;
use App\Enums\EnrollmentStatus;
use App\Enums\ProgressStatus;
use App\Models\Course;
use App\Models\Enrollment;
use App\Models\Lesson;
use App\Models\LessonProgress;
use App\Models\User;
use Illuminate\Support\Facades\DB;
use RuntimeException;

/**
 * Sequential module locking: a lesson is reachable only when every lesson
 * before it in curriculum order is completed. The first lesson starts
 * "available"; all others start "locked" and unlock one at a time.
 */
class ProgressService
{
    public function enroll(User $user, Course $course): Enrollment
    {
        return DB::transaction(function () use ($user, $course) {
            $enrollment = Enrollment::firstOrCreate(
                ['user_id' => $user->id, 'course_id' => $course->id],
                ['status' => EnrollmentStatus::Enrolled, 'enrolled_at' => now()],
            );
            $this->initialiseProgress($enrollment);
            return $enrollment;
        });
    }

    public function initialiseProgress(Enrollment $enrollment): void
    {
        $lessons = $enrollment->course->orderedLessons();
        foreach ($lessons as $index => $lesson) {
            LessonProgress::firstOrCreate(
                ['enrollment_id' => $enrollment->id, 'lesson_id' => $lesson->id],
                ['user_id' => $enrollment->user_id,
                 'status' => $index === 0 ? ProgressStatus::Available : ProgressStatus::Locked],
            );
        }
    }

    /** The lesson immediately before $lesson in curriculum order, or null. */
    public function previousLesson(Course $course, Lesson $lesson): ?Lesson
    {
        $ids = $course->orderedLessons()->pluck('id')->all();
        $position = array_search($lesson->id, $ids, true);
        if ($position === false || $position === 0) {
            return null;
        }
        return Lesson::find($ids[$position - 1]);
    }

    public function canAccessLesson(Enrollment $enrollment, Lesson $lesson): bool
    {
        $ids = $enrollment->course->orderedLessons()->pluck('id')->all();
        $position = array_search($lesson->id, $ids, true);
        if ($position === false) {
            // Not in this enrollment's course at all. Previously this fell
            // through previousLesson() === null and was treated as the
            // (always open) first lesson — a cross-course locking bypass.
            return false;
        }
        if ($position === 0) {
            return true; // first lesson is always open to an enrolled recruit
        }
        // Every earlier lesson must be complete, not just the immediate
        // predecessor, so inconsistent/legacy progress rows cannot skip.
        $earlierIds = array_slice($ids, 0, $position);
        $completed = LessonProgress::where('enrollment_id', $enrollment->id)
            ->whereIn('lesson_id', $earlierIds)
            ->where('status', ProgressStatus::Completed)
            ->count();
        return $completed === count($earlierIds);
    }

    public function markLessonComplete(Enrollment $enrollment, Lesson $lesson): LessonProgress
    {
        if (! $this->canAccessLesson($enrollment, $lesson)) {
            throw new RuntimeException('Lesson is locked: complete the previous lesson first.');
        }
        return DB::transaction(function () use ($enrollment, $lesson) {
            $progress = LessonProgress::firstOrCreate(
                ['enrollment_id' => $enrollment->id, 'lesson_id' => $lesson->id],
                ['user_id' => $enrollment->user_id],
            );
            // Idempotent re-completion keeps the original completion time.
            $progress->update([
                'status' => ProgressStatus::Completed,
                'completed_at' => $progress->completed_at ?? now(),
            ]);

            // Unlock exactly the next lesson in sequence.
            $ids = $enrollment->course->orderedLessons()->pluck('id')->all();
            $position = array_search($lesson->id, $ids, true);
            $nextId = $position === false ? null : ($ids[$position + 1] ?? null);
            if ($nextId !== null) {
                LessonProgress::where('enrollment_id', $enrollment->id)
                    ->where('lesson_id', $nextId)
                    ->where('status', ProgressStatus::Locked)
                    ->update(['status' => ProgressStatus::Available]);
            }
            $this->refreshEnrollmentStatus($enrollment);
            return $progress->fresh();
        });
    }

    public function progressPercent(Enrollment $enrollment): int
    {
        $lessonIds = $enrollment->course->orderedLessons()->pluck('id')->all();
        $total = count($lessonIds);
        if ($total === 0) {
            return 0;
        }
        // Only count this course's lessons: stale/foreign progress rows
        // must not inflate progress (previously >100% / false 100% was
        // possible, which also feeds certification eligibility).
        $done = LessonProgress::where('enrollment_id', $enrollment->id)
            ->whereIn('lesson_id', $lessonIds)
            ->where('status', ProgressStatus::Completed)->count();
        return min(100, (int) round($done / $total * 100));
    }

    public function allLessonsCompleted(Enrollment $enrollment): bool
    {
        return $this->progressPercent($enrollment) === 100
            && $enrollment->course->orderedLessons()->isNotEmpty();
    }

    private function refreshEnrollmentStatus(Enrollment $enrollment): void
    {
        if ($enrollment->status === EnrollmentStatus::Certified) {
            return;
        }
        $enrollment->update($this->allLessonsCompleted($enrollment)
            ? ['status' => EnrollmentStatus::Completed,
               'completed_at' => $enrollment->completed_at ?? now()]
            : ['status' => EnrollmentStatus::InProgress, 'completed_at' => null]);
    }
}
