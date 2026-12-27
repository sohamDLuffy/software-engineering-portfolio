<?php
namespace App\Models;
use App\Enums\EnrollmentStatus;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Illuminate\Database\Eloquent\Relations\HasOne;
class Enrollment extends Model
{
    use HasFactory;
    protected $fillable = ['user_id','course_id','status','enrolled_at','completed_at'];
    protected function casts(): array
    {
        return ['status' => EnrollmentStatus::class, 'enrolled_at' => 'datetime', 'completed_at' => 'datetime'];
    }
    public function user(): BelongsTo { return $this->belongsTo(User::class); }
    public function course(): BelongsTo { return $this->belongsTo(Course::class); }
    public function lessonProgress(): HasMany { return $this->hasMany(LessonProgress::class); }
    public function quizAttempts(): HasMany { return $this->hasMany(QuizAttempt::class); }
    public function certificate(): HasOne { return $this->hasOne(Certificate::class); }
}
