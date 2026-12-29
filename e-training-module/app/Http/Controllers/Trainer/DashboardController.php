<?php
namespace App\Http\Controllers\Trainer;
use App\Http\Controllers\Controller;
use App\Models\Enrollment;
use App\Models\QuizAttempt;
use App\Services\AnalyticsService;
use Illuminate\Http\Request;
use Illuminate\View\View;
class DashboardController extends Controller
{
    public function __invoke(Request $request, AnalyticsService $analytics): View
    {
        $courseIds = $request->user()->createdCourses()->pluck('id');
        $courseAnalytics = $request->user()->createdCourses()->get()
            ->map(fn ($course) => $analytics->courseAnalytics($course));
        return view('trainer.dashboard', [
            'courseAnalytics' => $courseAnalytics,
            'courses' => $request->user()->createdCourses()->withCount(['modules','enrollments'])->get(),
            'enrollments' => Enrollment::with(['user','course'])
                ->whereIn('course_id', $courseIds)->latest()->take(15)->get(),
            'attempts' => QuizAttempt::with(['user','quiz'])
                ->whereHas('quiz', fn ($q) => $q->whereIn('course_id', $courseIds))
                ->latest()->take(15)->get(),
        ]);
    }
}
