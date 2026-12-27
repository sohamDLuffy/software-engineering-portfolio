<?php
namespace App\Models;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
class TabSwitchEvent extends Model
{
    protected $fillable = ['user_id','quiz_attempt_id','lesson_id','event_type','metadata','occurred_at'];
    protected function casts(): array { return ['metadata' => 'array', 'occurred_at' => 'datetime']; }
    public function user(): BelongsTo { return $this->belongsTo(User::class); }
    public function attempt(): BelongsTo { return $this->belongsTo(QuizAttempt::class, 'quiz_attempt_id'); }
    public function lesson(): BelongsTo { return $this->belongsTo(Lesson::class); }
}
