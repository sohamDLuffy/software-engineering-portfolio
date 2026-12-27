<?php
namespace App\Http\Controllers;
use App\Models\QuizAttempt;
use App\Services\QuizService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
/** Receives tab-switch beacons from resources/js/tab-switch-guard.js. */
class TabSwitchController extends Controller
{
    public function store(Request $request, QuizService $quizzes): JsonResponse
    {
        $data = $request->validate([
            'quiz_attempt_id' => ['nullable','exists:quiz_attempts,id'],
            'event_type' => ['required','in:visibility_hidden,window_blur'],
        ]);
        $attempt = isset($data['quiz_attempt_id'])
            ? QuizAttempt::where('user_id', $request->user()->id)->find($data['quiz_attempt_id'])
            : null;
        abort_if(isset($data['quiz_attempt_id']) && $attempt === null, 403,
            'Quiz attempt does not belong to this user.');
        $quizzes->recordTabSwitch($request->user(), $attempt, $data['event_type']);
        $attempt?->refresh();
        return response()->json([
            'tab_switch_count' => $attempt?->tab_switch_count ?? 0,
            'locked' => $attempt?->status->value === 'locked',
            'limit' => $attempt?->quiz->tab_switch_limit ?? config('etraining.tab_switch_limit'),
        ]);
    }
}
