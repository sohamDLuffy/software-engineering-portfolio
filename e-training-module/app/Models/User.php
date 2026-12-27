<?php
namespace App\Models;
use App\Enums\UserRole;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;
use Laravel\Sanctum\HasApiTokens;

class User extends Authenticatable
{
    use HasFactory, Notifiable, HasApiTokens;
    protected $fillable = ['name','email','password','role','is_archived','archived_at','archived_by'];
    protected $hidden = ['password','remember_token'];
    protected function casts(): array
    {
        return [
            'email_verified_at' => 'datetime',
            'password' => 'hashed',
            'role' => UserRole::class,
            'is_archived' => 'boolean',
            'archived_at' => 'datetime',
        ];
    }
    public function isAdmin(): bool { return $this->role === UserRole::Admin; }
    public function isTrainer(): bool { return $this->role === UserRole::Trainer; }
    public function isRecruit(): bool { return $this->role === UserRole::Recruit; }
    public function archivedBy(): BelongsTo { return $this->belongsTo(User::class, 'archived_by'); }
    public function enrollments(): HasMany { return $this->hasMany(Enrollment::class); }
    public function lessonProgress(): HasMany { return $this->hasMany(LessonProgress::class); }
    public function quizAttempts(): HasMany { return $this->hasMany(QuizAttempt::class); }
    public function certificates(): HasMany { return $this->hasMany(Certificate::class); }
    public function mediaAssets(): HasMany { return $this->hasMany(MediaAsset::class, 'uploaded_by'); }
    public function createdCourses(): HasMany { return $this->hasMany(Course::class, 'created_by'); }
    public function tabSwitchEvents(): HasMany { return $this->hasMany(TabSwitchEvent::class); }
    public function scopeActive($query) { return $query->where('is_archived', false); }
    public function scopeArchived($query) { return $query->where('is_archived', true); }
    public function scopeRole($query, UserRole $role) { return $query->where('role', $role->value); }
}
