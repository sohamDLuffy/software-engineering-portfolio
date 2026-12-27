<?php
namespace App\Http\Controllers;
use App\Http\Requests\StoreCourseRequest;
use App\Models\Course;
use App\Services\ProgressService;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;
class CourseController extends Controller
{
    public function index(Request $request): View
    {
        $courses = $request->user()->isRecruit()
            ? Course::published()->withCount('modules')->get()
            : Course::withCount('modules')->get();
        return view('courses.index', compact('courses'));
    }
    public function store(StoreCourseRequest $request): RedirectResponse
    {
        $course = Course::create([...$request->validated(), 'created_by' => $request->user()->id]);
        return redirect()->route('courses.show', $course)->with('status', 'Course created.');
    }
    public function show(Request $request, Course $course, ProgressService $progress): View
    {
        $this->authorize('view', $course);
        $course->load('modules.lessons.mediaAsset', 'quizzes');
        $enrollment = $request->user()->enrollments()->where('course_id', $course->id)->first();
        $progressByLesson = $enrollment
            ? $enrollment->lessonProgress()->get()->keyBy('lesson_id') : collect();
        return view('courses.show', compact('course', 'enrollment', 'progressByLesson'));
    }
    public function update(StoreCourseRequest $request, Course $course): RedirectResponse
    {
        $this->authorize('update', $course);
        $course->update($request->validated());
        return back()->with('status', 'Course updated.');
    }
    public function destroy(Course $course): RedirectResponse
    {
        $this->authorize('delete', $course);
        $course->delete();
        return redirect()->route('courses.index')->with('status', 'Course deleted.');
    }
    public function enroll(Request $request, Course $course, ProgressService $progress): RedirectResponse
    {
        $this->authorize('view', $course);
        $progress->enroll($request->user(), $course);
        return redirect()->route('courses.show', $course)->with('status', 'Enrolled. First lesson unlocked.');
    }
}
