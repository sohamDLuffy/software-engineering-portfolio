<?php
namespace Database\Factories;
use App\Enums\ProgressStatus;
use App\Models\Enrollment;
use App\Models\Lesson;
use App\Models\User;
use Illuminate\Database\Eloquent\Factories\Factory;
/** @extends Factory<\App\Models\LessonProgress> */
class LessonProgressFactory extends Factory
{
    public function definition(): array
    {
        return ['enrollment_id' => Enrollment::factory(), 'lesson_id' => Lesson::factory(),
            'user_id' => User::factory(),
            'status' => ProgressStatus::Locked];
    }
}
