<?php
namespace App\Http\Controllers\Api;
use App\Http\Controllers\Controller;
use App\Models\Course;
use App\Services\ProgressService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
class CourseController extends Controller
{
    public function index(): JsonResponse
    {
        return response()->json(Course::published()->withCount('modules')->get());
    }
    public function progress(Request $request, Course $course, ProgressService $progress): JsonResponse
    {
        $enrollment = $request->user()->enrollments()->where('course_id', $course->id)->first();
        abort_if($enrollment === null, 404, 'Not enrolled in this course.');
        return response()->json([
            'course' => $course->slug,
            'status' => $enrollment->status->value,
            'progress_percent' => $progress->progressPercent($enrollment),
        ]);
    }
}
