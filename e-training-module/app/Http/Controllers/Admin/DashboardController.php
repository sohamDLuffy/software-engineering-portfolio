<?php
namespace App\Http\Controllers\Admin;
use App\Enums\UserRole;
use App\Http\Controllers\Controller;
use App\Models\Certificate;
use App\Models\Course;
use App\Models\QuizAttempt;
use App\Models\TabSwitchEvent;
use App\Models\User;
use Illuminate\View\View;
class DashboardController extends Controller
{
    public function __invoke(): View
    {
        return view('admin.dashboard', [
            'stats' => [
                'recruits' => User::role(UserRole::Recruit)->active()->count(),
                'trainers' => User::role(UserRole::Trainer)->active()->count(),
                'archived' => User::archived()->count(),
                'courses' => Course::count(),
                'certificates' => Certificate::whereNull('revoked_at')->count(),
                'tabSwitchEvents' => TabSwitchEvent::count(),
            ],
            'recentAttempts' => QuizAttempt::with(['user','quiz'])->latest()->take(10)->get(),
            'recentCertificates' => Certificate::with(['user','course'])->latest('issued_at')->take(5)->get(),
        ]);
    }
}
