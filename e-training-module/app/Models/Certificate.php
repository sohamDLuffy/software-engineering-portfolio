<?php
namespace App\Models;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
class Certificate extends Model
{
    use HasFactory;
    protected $fillable = ['user_id','course_id','enrollment_id','certificate_number','issued_at','revoked_at'];
    protected function casts(): array { return ['issued_at' => 'datetime', 'revoked_at' => 'datetime']; }
    public function user(): BelongsTo { return $this->belongsTo(User::class); }
    public function course(): BelongsTo { return $this->belongsTo(Course::class); }
    public function enrollment(): BelongsTo { return $this->belongsTo(Enrollment::class); }
    public function isRevoked(): bool { return $this->revoked_at !== null; }
    public function getRouteKeyName(): string { return 'certificate_number'; }
}
