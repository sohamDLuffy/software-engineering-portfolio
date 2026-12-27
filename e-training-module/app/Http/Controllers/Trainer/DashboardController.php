<?php
namespace App\Http\Controllers\Trainer;
use App\Http\Controllers\Controller;
use App\Models\Enrollment;
use App\Models\QuizAttempt;
use Illuminate\Http\Request;
use Illuminate\View\View;
class DashboardController extends Controller
{
    public function __invoke(Request $request): View
    {
        $courseIds = $request->user()->createdCourses()->pluck('id');
        return view('trainer.dashboard', [
            'courses' => $request->user()->createdCourses()->withCount(['modules','enrollments'])->get(),
            'enrollments' => Enrollment::with(['user','course'])
                ->whereIn('course_id', $courseIds)->latest()->take(15)->get(),
            'attempts' => QuizAttempt::with(['user','quiz'])
                ->whereHas('quiz', fn ($q) => $q->whereIn('course_id', $courseIds))
                ->latest()->take(15)->get(),
        ]);
    }
}
