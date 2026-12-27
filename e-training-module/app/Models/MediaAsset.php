<?php
namespace App\Models;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Illuminate\Support\Facades\Storage;
class MediaAsset extends Model
{
    use HasFactory;
    protected $fillable = ['uploaded_by','kind','original_name','path','mime_type','size_bytes'];
    public function uploader(): BelongsTo { return $this->belongsTo(User::class, 'uploaded_by'); }
    public function lessons(): HasMany { return $this->hasMany(Lesson::class); }
    public function url(): string { return Storage::disk('public')->url($this->path); }
    public function isVideo(): bool { return $this->kind === 'video'; }
}
