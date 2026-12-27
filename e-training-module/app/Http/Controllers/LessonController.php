<?php
namespace App\Http\Controllers;
use App\Models\Lesson;
use App\Services\ProgressService;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;
class LessonController extends Controller
{
    public function show(Request $request, Lesson $lesson): View
    {
        $this->authorize('view', $lesson); // LessonPolicy enforces sequential locking
        $lesson->load('module.course', 'mediaAsset');
        return view('lessons.show', compact('lesson'));
    }
    public function complete(Request $request, Lesson $lesson, ProgressService $progress): RedirectResponse
    {
        $enrollment = $request->user()->enrollments()
            ->where('course_id', $lesson->module->course_id)->firstOrFail();
        try {
            $progress->markLessonComplete($enrollment, $lesson);
        } catch (\RuntimeException $e) {
            return back()->withErrors(['lesson' => $e->getMessage()]);
        }
        return redirect()->route('courses.show', $lesson->module->course)
            ->with('status', 'Lesson completed. Next lesson unlocked.');
    }
}
