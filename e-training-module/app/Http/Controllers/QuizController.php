<?php
namespace App\Http\Controllers;
use App\Http\Requests\StoreQuizRequest;
use App\Http\Requests\SubmitQuizRequest;
use App\Models\Course;
use App\Models\Quiz;
use App\Models\QuizAttempt;
use App\Services\CertificationService;
use App\Services\QuizService;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;
class QuizController extends Controller
{
    public function store(StoreQuizRequest $request): RedirectResponse
    {
        $data = array_filter($request->validated(), fn ($v) => $v !== null);
        $course = Course::findOrFail($data['course_id']);
        abort_unless($request->user()->isAdmin() || $course->created_by === $request->user()->id,
            403, 'Trainers can only add quizzes to their own courses.');
        $quiz = Quiz::create($data);
        return redirect()->route('courses.show', $quiz->course)->with('status', 'Quiz created.');
    }
    public function show(Request $request, Quiz $quiz, QuizService $quizzes): View|RedirectResponse
    {
        $this->authorize('attempt', $quiz);
        $enrollment = $request->user()->enrollments()->where('course_id', $quiz->course_id)->first();
        try {
            $attempt = $quizzes->startAttempt($request->user(), $quiz, $enrollment);
        } catch (\RuntimeException $e) {
            return redirect()->route('courses.show', $quiz->course)->withErrors(['quiz' => $e->getMessage()]);
        }
        return view('quizzes.show', [
            'quiz' => $quiz, 'attempt' => $attempt,
            'questions' => $attempt->orderedQuestions(),
        ]);
    }
    public function submit(SubmitQuizRequest $request, Quiz $quiz, QuizAttempt $attempt,
                           QuizService $quizzes, CertificationService $certs): RedirectResponse
    {
        abort_unless($attempt->user_id === $request->user()->id && $attempt->quiz_id === $quiz->id, 403);
        try {
            $attempt = $quizzes->submitAttempt($attempt, $request->input('answers', []));
        } catch (\RuntimeException $e) {
            return redirect()->route('quizzes.result', [$quiz, $attempt])->withErrors(['quiz' => $e->getMessage()]);
        }
        // Passing the final quiz may complete the certification workflow.
        if ($attempt->isPassed() && $attempt->enrollment && $certs->isEligible($attempt->enrollment)) {
            $certs->issueCertificate($attempt->enrollment);
        }
        return redirect()->route('quizzes.result', [$quiz, $attempt]);
    }
    public function result(Request $request, Quiz $quiz, QuizAttempt $attempt): View
    {
        abort_unless($attempt->quiz_id === $quiz->id, 404);
        abort_unless($attempt->user_id === $request->user()->id || $request->user()->isAdmin()
            || $quiz->course->created_by === $request->user()->id, 403);
        $attempt->load('answers.question');
        return view('quizzes.result', compact('quiz', 'attempt'));
    }
}
