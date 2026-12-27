<?php
namespace App\Models;
use App\Enums\AttemptStatus;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;
class QuizAttempt extends Model
{
    use HasFactory;
    protected $fillable = ['quiz_id','user_id','enrollment_id','status','score','question_order','tab_switch_count','started_at','submitted_at'];
    protected function casts(): array
    {
        return ['status' => AttemptStatus::class, 'question_order' => 'array',
                'started_at' => 'datetime', 'submitted_at' => 'datetime', 'score' => 'integer'];
    }
    public function quiz(): BelongsTo { return $this->belongsTo(Quiz::class); }
    public function user(): BelongsTo { return $this->belongsTo(User::class); }
    public function enrollment(): BelongsTo { return $this->belongsTo(Enrollment::class); }
    public function answers(): HasMany { return $this->hasMany(QuizAnswer::class); }
    public function tabSwitchEvents(): HasMany { return $this->hasMany(TabSwitchEvent::class); }
    public function isPassed(): bool { return $this->status === AttemptStatus::Passed; }
    /** Questions in this attempt's (possibly randomised) presentation order. */
    public function orderedQuestions()
    {
        $ids = array_map('intval', $this->question_order ?? []);
        if ($ids === []) {
            // Legacy attempt without a persisted order: show the quiz's
            // questions rather than a blank quiz page.
            return $this->quiz->questions()->get();
        }
        return Question::whereIn('id', $ids)->get()
            ->sortBy(fn ($q) => array_search($q->id, $ids, true))->values();
    }
}
