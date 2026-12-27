<?php
use App\Http\Controllers\Admin\DashboardController as AdminDashboard;
use App\Http\Controllers\Admin\MediaController;
use App\Http\Controllers\Admin\UserController;
use App\Http\Controllers\AuthController;
use App\Http\Controllers\CertificateController;
use App\Http\Controllers\CourseController;
use App\Http\Controllers\LessonController;
use App\Http\Controllers\QuizController;
use App\Http\Controllers\Recruit\DashboardController as RecruitDashboard;
use App\Http\Controllers\TabSwitchController;
use App\Http\Controllers\Trainer\DashboardController as TrainerDashboard;
use Illuminate\Support\Facades\Route;

Route::view('/', 'welcome')->name('welcome');
Route::get('/certificates/verify/{certificate}', [CertificateController::class, 'verify'])
    ->name('certificates.verify');

Route::middleware('guest')->group(function () {
    Route::get('/login', [AuthController::class, 'showLogin'])->name('login');
    Route::post('/login', [AuthController::class, 'login']);
});

Route::middleware(['auth', 'not-archived'])->group(function () {
    Route::post('/logout', [AuthController::class, 'logout'])->name('logout');

    // Role-based dashboards
    Route::get('/admin', AdminDashboard::class)->middleware('role:admin')->name('admin.dashboard');
    Route::get('/trainer', TrainerDashboard::class)->middleware('role:trainer')->name('trainer.dashboard');
    Route::get('/recruit', RecruitDashboard::class)->middleware('role:recruit')->name('recruit.dashboard');

    // Admin CMS + user archiving
    Route::middleware('role:admin')->prefix('admin')->group(function () {
        Route::get('/users', [UserController::class, 'index'])->name('admin.users.index');
        Route::post('/users/{user}/archive', [UserController::class, 'archive'])->name('admin.users.archive');
        Route::post('/users/{user}/restore', [UserController::class, 'restore'])->name('admin.users.restore');
        Route::get('/media', [MediaController::class, 'index'])->name('admin.media.index');
        Route::post('/media', [MediaController::class, 'store'])->name('admin.media.store');
        Route::delete('/media/{media}', [MediaController::class, 'destroy'])->name('admin.media.destroy');
    });
    // Trainers may also upload lesson media through the same CMS endpoints.
    Route::post('/media', [MediaController::class, 'store'])
        ->middleware('role:trainer')->name('trainer.media.store');

    // Courses, lessons (sequential locking enforced by LessonPolicy/service)
    Route::resource('courses', CourseController::class)->except(['create', 'edit']);
    Route::post('/courses/{course}/enroll', [CourseController::class, 'enroll'])->name('courses.enroll');
    Route::get('/lessons/{lesson}', [LessonController::class, 'show'])->name('lessons.show');
    Route::post('/lessons/{lesson}/complete', [LessonController::class, 'complete'])->name('lessons.complete');

    // Quizzes (randomised order, tab-switch guard, scoring)
    Route::post('/quizzes', [QuizController::class, 'store'])->middleware('role:admin,trainer')->name('quizzes.store');
    Route::get('/quizzes/{quiz}', [QuizController::class, 'show'])->name('quizzes.show');
    Route::post('/quizzes/{quiz}/attempts/{attempt}/submit', [QuizController::class, 'submit'])->name('quizzes.submit');
    Route::get('/quizzes/{quiz}/attempts/{attempt}/result', [QuizController::class, 'result'])->name('quizzes.result');
    Route::post('/tab-switch-events', [TabSwitchController::class, 'store'])->name('tab-switch.store');

    // Certificates
    Route::get('/certificates', [CertificateController::class, 'index'])->name('certificates.index');
    Route::post('/certificates/claim', [CertificateController::class, 'claim'])->name('certificates.claim');
    Route::get('/certificates/{certificate}', [CertificateController::class, 'show'])->name('certificates.show');
});
