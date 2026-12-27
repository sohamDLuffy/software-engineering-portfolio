<?php
namespace Database\Factories;
use App\Enums\AttemptStatus;
use App\Models\Quiz;
use App\Models\User;
use Illuminate\Database\Eloquent\Factories\Factory;
/** @extends Factory<\App\Models\QuizAttempt> */
class QuizAttemptFactory extends Factory
{
    public function definition(): array
    {
        return ['quiz_id' => Quiz::factory(), 'user_id' => User::factory(),
            'status' => AttemptStatus::InProgress, 'question_order' => [],
            'tab_switch_count' => 0, 'started_at' => now()];
    }
}
