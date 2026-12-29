<?php
namespace App\Http\Controllers\Api;
use App\Http\Controllers\Controller;
use App\Models\Course;
use App\Models\Quiz;
use App\Services\AnalyticsService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

/**
 * Analytics JSON API. Course/quiz analytics are trainer/admin only
 * (trainers see their own courses); next-lesson is the learner's own.
 */
class AnalyticsController extends Controller
{
    public function course(Request $request, Course $course,
                           AnalyticsService $analytics): JsonResponse
    {
        $this->authorizeTrainerOrAdmin($request, $course->created_by);
        return response()->json($analytics->courseAnalytics($course));
    }

    public function quiz(Request $request, Quiz $quiz,
                         AnalyticsService $analytics): JsonResponse
    {
        $this->authorizeTrainerOrAdmin($request, $quiz->course?->created_by);
        return response()->json(array_merge(
            ['quiz_id' => $quiz->id, 'title' => $quiz->title],
            $analytics->quizInsightsFor($quiz)));
    }

    public function nextLesson(Request $request, Course $course,
                               AnalyticsService $analytics): JsonResponse
    {
        $enrollment = $request->user()->enrollments()
            ->where('course_id', $course->id)->first();
        abort_if($enrollment === null, 404, 'Not enrolled in this course.');
        return response()->json(array_merge(
            ['course' => $course->slug], $analytics->nextLessonFor($enrollment)));
    }

    private function authorizeTrainerOrAdmin(Request $request, ?int $ownerId): void
    {
        $user = $request->user();
        abort_unless($user->isAdmin()
            || ($user->isTrainer() && $ownerId === $user->id),
            403, 'Analytics are available to the course trainer and admins.');
    }
}
