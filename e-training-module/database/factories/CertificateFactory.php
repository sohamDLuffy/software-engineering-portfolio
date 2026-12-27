<?php
namespace Database\Factories;
use App\Models\Course;
use App\Models\Enrollment;
use App\Models\User;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;
/** @extends Factory<\App\Models\Certificate> */
class CertificateFactory extends Factory
{
    public function definition(): array
    {
        return ['user_id' => User::factory(), 'course_id' => Course::factory(),
            'enrollment_id' => Enrollment::factory(),
            'certificate_number' => 'ET-'.now()->format('Y').'-'.Str::upper(Str::random(8)),
            'issued_at' => now()];
    }
}
