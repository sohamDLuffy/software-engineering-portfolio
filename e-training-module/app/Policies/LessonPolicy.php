<?php
namespace App\Policies;
use App\Models\Lesson;
use App\Models\User;
use App\Services\ProgressService;
class LessonPolicy
{
    public function __construct(private ProgressService $progress) {}
    public function view(User $user, Lesson $lesson): bool
    {
        if ($user->isAdmin() || $user->isTrainer()) {
            return true;
        }
        $enrollment = $user->enrollments()
            ->where('course_id', $lesson->module->course_id)->first();
        return $enrollment !== null && $this->progress->canAccessLesson($enrollment, $lesson);
    }
}
