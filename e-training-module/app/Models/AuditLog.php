<?php
namespace App\Models;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\MorphTo;
class AuditLog extends Model
{
    protected $fillable = ['actor_id','action','subject_type','subject_id','metadata'];
    protected function casts(): array { return ['metadata' => 'array']; }
    public function actor(): BelongsTo { return $this->belongsTo(User::class, 'actor_id'); }
    public function subject(): MorphTo { return $this->morphTo(); }
    public static function record(?User $actor, string $action, ?Model $subject = null, array $metadata = []): self
    {
        return static::create([
            'actor_id' => $actor?->id, 'action' => $action,
            'subject_type' => $subject ? $subject::class : null,
            'subject_id' => $subject?->getKey(), 'metadata' => $metadata,
        ]);
    }
}
