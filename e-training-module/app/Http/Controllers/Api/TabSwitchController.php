<?php
namespace App\Http\Controllers\Api;
use App\Http\Controllers\Controller;
use App\Http\Controllers\TabSwitchController as WebTabSwitchController;
use App\Services\QuizService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
class TabSwitchController extends Controller
{
    public function store(Request $request, QuizService $quizzes): JsonResponse
    {
        return app(WebTabSwitchController::class)->store($request, $quizzes);
    }
}
