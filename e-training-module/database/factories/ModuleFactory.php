<?php
namespace Database\Factories;
use App\Models\Course;
use Illuminate\Database\Eloquent\Factories\Factory;
/** @extends Factory<\App\Models\Module> */
class ModuleFactory extends Factory
{
    public function definition(): array
    {
        return ['course_id' => Course::factory(), 'title' => fake()->sentence(2),
            'description' => fake()->sentence(), 'sort_order' => 1];
    }
}
