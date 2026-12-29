<?php
namespace App\Http\Controllers\Recruit;
use App\Http\Controllers\Controller;
use App\Models\Course;
use App\Services\AnalyticsService;
use App\Services\CertificationService;
use App\Services\ProgressService;
use Illuminate\Http\Request;
use Illuminate\View\View;
class DashboardController extends Controller
{
    public function __invoke(Request $request, ProgressService $progress, CertificationService $certs, AnalyticsService $analytics): View
    {
        $enrollments = $request->user()->enrollments()->with('course.modules.lessons')->get()
            ->each(function ($enrollment) use ($progress, $certs, $analytics) {
                $enrollment->progress_percent = $progress->progressPercent($enrollment);
                $enrollment->missing = $certs->missingRequirements($enrollment);
                $enrollment->next_step = $analytics->nextLessonFor($enrollment);
            });
        $enrolledIds = $enrollments->pluck('course_id');
        return view('recruit.dashboard', [
            'enrollments' => $enrollments,
            'availableCourses' => Course::published()->whereNotIn('id', $enrolledIds)->get(),
            'certificates' => $request->user()->certificates()->with('course')->latest('issued_at')->get(),
        ]);
    }
}
