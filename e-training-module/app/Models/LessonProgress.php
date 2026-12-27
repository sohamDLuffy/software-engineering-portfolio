<?php
namespace App\Models;
use App\Enums\ProgressStatus;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
class LessonProgress extends Model
{
    use HasFactory;
    protected $table = 'lesson_progress';
    protected $fillable = ['enrollment_id','lesson_id','user_id','status','completed_at'];
    protected function casts(): array { return ['status' => ProgressStatus::class, 'completed_at' => 'datetime']; }
    public function enrollment(): BelongsTo { return $this->belongsTo(Enrollment::class); }
    public function lesson(): BelongsTo { return $this->belongsTo(Lesson::class); }
    public function user(): BelongsTo { return $this->belongsTo(User::class); }
    public function isCompleted(): bool { return $this->status === ProgressStatus::Completed; }
    public function isLocked(): bool { return $this->status === ProgressStatus::Locked; }
}
