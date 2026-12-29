<?php
use App\Http\Controllers\Api\AnalyticsController;
use App\Http\Controllers\Api\CourseController;
use App\Http\Controllers\Api\TabSwitchController;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;

Route::get('/health', fn () => response()->json(['status' => 'ok']))->name('api.health');
Route::middleware(['auth:sanctum', 'not-archived'])->group(function () {
    Route::get('/user', fn (Request $request) => $request->user())->name('api.user');
    Route::get('/courses', [CourseController::class, 'index'])->name('api.courses.index');
    Route::get('/courses/{course}/progress', [CourseController::class, 'progress'])->name('api.courses.progress');
    Route::get('/courses/{course}/analytics', [AnalyticsController::class, 'course'])
        ->name('api.courses.analytics');
    Route::get('/courses/{course}/next-lesson', [AnalyticsController::class, 'nextLesson'])
        ->name('api.courses.next-lesson');
    Route::get('/quizzes/{quiz}/insights', [AnalyticsController::class, 'quiz'])
        ->name('api.quizzes.insights');
    Route::post('/tab-switch-events', [TabSwitchController::class, 'store'])->name('api.tab-switch.store');
});
