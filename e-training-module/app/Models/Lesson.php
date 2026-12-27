<?php
namespace App\Models;
use App\Enums\LessonType;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;
class Lesson extends Model
{
    use HasFactory;
    protected $fillable = ['module_id','media_asset_id','title','type','body','sort_order'];
    protected function casts(): array { return ['type' => LessonType::class]; }
    public function module(): BelongsTo { return $this->belongsTo(Module::class); }
    public function mediaAsset(): BelongsTo { return $this->belongsTo(MediaAsset::class); }
    public function progress(): HasMany { return $this->hasMany(LessonProgress::class); }
}
