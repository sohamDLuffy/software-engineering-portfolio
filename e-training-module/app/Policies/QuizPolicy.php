<?php
namespace App\Policies;
use App\Models\Quiz;
use App\Models\User;
class QuizPolicy
{
    public function view(User $user, Quiz $quiz): bool
    {
        return $user->isAdmin() || $user->isTrainer()
            || $user->enrollments()->where('course_id', $quiz->course_id)->exists();
    }
    public function attempt(User $user, Quiz $quiz): bool { return $this->view($user, $quiz) && ! $user->is_archived; }
}
