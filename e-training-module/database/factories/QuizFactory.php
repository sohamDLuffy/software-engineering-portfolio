<?php
namespace Database\Factories;
use App\Models\Course;
use Illuminate\Database\Eloquent\Factories\Factory;
/** @extends Factory<\App\Models\Quiz> */
class QuizFactory extends Factory
{
    public function definition(): array
    {
        return ['course_id' => Course::factory(), 'title' => fake()->sentence(3),
            'passing_score' => 70, 'time_limit_minutes' => 15,
            'randomise_questions' => true, 'max_attempts' => 3, 'tab_switch_limit' => 3];
    }
}
