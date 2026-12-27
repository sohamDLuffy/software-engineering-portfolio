<?php
namespace Database\Factories;
use App\Models\User;
use Illuminate\Database\Eloquent\Factories\Factory;
/** @extends Factory<\App\Models\MediaAsset> */
class MediaAssetFactory extends Factory
{
    public function definition(): array
    {
        return ['uploaded_by' => User::factory()->trainer(), 'kind' => 'video',
            'original_name' => 'lesson.mp4', 'path' => 'media/video/'.fake()->uuid().'.mp4',
            'mime_type' => 'video/mp4', 'size_bytes' => 1024];
    }
}
