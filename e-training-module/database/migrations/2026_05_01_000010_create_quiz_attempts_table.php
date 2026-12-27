<?php
use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;
return new class extends Migration {
    public function up(): void {
        Schema::create('quiz_attempts', function (Blueprint $table) {
            $table->id();
            $table->foreignId('quiz_id')->constrained()->cascadeOnDelete();
            $table->foreignId('user_id')->constrained()->cascadeOnDelete();
            $table->foreignId('enrollment_id')->nullable()->constrained()->nullOnDelete();
            $table->enum('status', ['in_progress','submitted','passed','failed','locked'])->default('in_progress')->index();
            $table->unsignedTinyInteger('score')->nullable();
            $table->json('question_order')->nullable();
            $table->unsignedInteger('tab_switch_count')->default(0);
            $table->timestamp('started_at')->nullable();
            $table->timestamp('submitted_at')->nullable();
            $table->timestamps();
            $table->index(['user_id','quiz_id','status']);
        });
    }
    public function down(): void { Schema::dropIfExists('quiz_attempts'); }
};
