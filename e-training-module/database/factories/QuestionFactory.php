<?php
namespace Database\Factories;
use App\Models\Quiz;
use Illuminate\Database\Eloquent\Factories\Factory;
/** @extends Factory<\App\Models\Question> */
class QuestionFactory extends Factory
{
    public function definition(): array
    {
        return ['quiz_id' => Quiz::factory(), 'prompt' => fake()->sentence().'?',
            'options' => ['Alpha','Beta','Gamma','Delta'], 'correct_option_index' => 0, 'sort_order' => 1];
    }
}
