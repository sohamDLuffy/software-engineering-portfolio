<?php
namespace App\Models;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Illuminate\Database\Eloquent\Relations\HasManyThrough;
class Course extends Model
{
    use HasFactory;
    protected $fillable = ['title','slug','description','created_by','is_published','passing_score'];
    protected function casts(): array { return ['is_published' => 'boolean', 'passing_score' => 'integer']; }
    public function creator(): BelongsTo { return $this->belongsTo(User::class, 'created_by'); }
    public function modules(): HasMany { return $this->hasMany(Module::class)->orderBy('sort_order'); }
    public function lessons(): HasManyThrough { return $this->hasManyThrough(Lesson::class, Module::class); }
    public function enrollments(): HasMany { return $this->hasMany(Enrollment::class); }
    public function quizzes(): HasMany { return $this->hasMany(Quiz::class); }
    public function certificates(): HasMany { return $this->hasMany(Certificate::class); }
    public function scopePublished($query) { return $query->where('is_published', true); }
    /** Lessons in strict curriculum order (module order, then lesson order). */
    public function orderedLessons()
    {
        return Lesson::query()
            ->join('modules', 'modules.id', '=', 'lessons.module_id')
            ->where('modules.course_id', $this->id)
            ->orderBy('modules.sort_order')->orderBy('lessons.sort_order')
            ->select('lessons.*')->get();
    }
}
