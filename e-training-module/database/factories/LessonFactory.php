<?php
namespace Database\Factories;
use App\Enums\LessonType;
use App\Models\Module;
use Illuminate\Database\Eloquent\Factories\Factory;
/** @extends Factory<\App\Models\Lesson> */
class LessonFactory extends Factory
{
    public function definition(): array
    {
        return ['module_id' => Module::factory(), 'title' => fake()->sentence(3),
            'type' => LessonType::Text, 'body' => fake()->paragraph(), 'sort_order' => 1];
    }
}
