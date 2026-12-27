<?php
namespace App\Models;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;
class Question extends Model
{
    use HasFactory;
    protected $fillable = ['quiz_id','prompt','options','correct_option_index','explanation','sort_order'];
    protected $hidden = ['correct_option_index'];
    protected function casts(): array { return ['options' => 'array', 'correct_option_index' => 'integer']; }
    public function quiz(): BelongsTo { return $this->belongsTo(Quiz::class); }
    public function answers(): HasMany { return $this->hasMany(QuizAnswer::class); }
    public function isCorrect(?int $selected): bool { return $selected !== null && $selected === $this->correct_option_index; }
}
