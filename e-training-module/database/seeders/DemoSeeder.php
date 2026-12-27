<?php
namespace Database\Seeders;
use App\Enums\LessonType;
use App\Enums\UserRole;
use App\Models\Course;
use App\Models\Lesson;
use App\Models\Module;
use App\Models\Question;
use App\Models\Quiz;
use App\Models\User;
use App\Services\ProgressService;
use Illuminate\Database\Seeder;
use Illuminate\Support\Facades\Hash;

/**
 * FICTIONAL demo data only — invented people, courses and questions.
 * Demo logins (password for all: "password"):
 *   admin@demo.test / trainer@demo.test / recruit@demo.test
 */
class DemoSeeder extends Seeder
{
    public function run(): void
    {
        $admin = User::updateOrCreate(['email' => 'admin@demo.test'], [
            'name' => 'Asha Admin (demo)', 'password' => Hash::make('password'), 'role' => UserRole::Admin]);
        $trainer = User::updateOrCreate(['email' => 'trainer@demo.test'], [
            'name' => 'Tejas Trainer (demo)', 'password' => Hash::make('password'), 'role' => UserRole::Trainer]);
        $recruit = User::updateOrCreate(['email' => 'recruit@demo.test'], [
            'name' => 'Riya Recruit (demo)', 'password' => Hash::make('password'), 'role' => UserRole::Recruit]);
        User::updateOrCreate(['email' => 'archived@demo.test'], [
            'name' => 'Old Recruit (demo, archived)', 'password' => Hash::make('password'),
            'role' => UserRole::Recruit, 'is_archived' => true, 'archived_at' => now(), 'archived_by' => $admin->id]);

        $course = Course::updateOrCreate(['slug' => 'new-recruit-onboarding'], [
            'title' => 'New Recruit Onboarding', 'created_by' => $trainer->id,
            'description' => 'Fictional onboarding path: company basics, tools, and workplace conduct.',
            'is_published' => true, 'passing_score' => 70]);

        $curriculum = [
            'Welcome & Company Basics' => [
                ['Welcome aboard', LessonType::Video, 'Intro video placeholder (upload real media via Admin > Media).'],
                ['Our values in practice', LessonType::Text, 'Fictional values overview for demonstration.'],
            ],
            'Tools & Workflow' => [
                ['Setting up your workstation', LessonType::Photo, 'Photo walkthrough placeholder.'],
                ['Ticket workflow basics', LessonType::Text, 'How a fictional ticket moves from open to done.'],
            ],
            'Conduct & Compliance' => [
                ['Code of conduct', LessonType::Text, 'Fictional conduct summary.'],
                ['Data handling essentials', LessonType::Text, 'Never share credentials; lock your screen.'],
            ],
        ];
        foreach ($curriculum as $moduleTitle => $lessons) {
            $module = Module::firstOrCreate(
                ['course_id' => $course->id, 'title' => $moduleTitle],
                ['sort_order' => Module::where('course_id', $course->id)->count() + 1]);
            foreach ($lessons as $i => [$title, $type, $body]) {
                Lesson::firstOrCreate(
                    ['module_id' => $module->id, 'title' => $title],
                    ['type' => $type, 'body' => $body, 'sort_order' => $i + 1]);
            }
        }

        $quiz = Quiz::firstOrCreate(['course_id' => $course->id, 'title' => 'Onboarding Knowledge Check'], [
            'passing_score' => 70, 'time_limit_minutes' => 15,
            'randomise_questions' => true, 'max_attempts' => 3, 'tab_switch_limit' => 3]);
        $questions = [
            ['What should you do with your password?', ['Share it with your buddy','Never share it','Write it on a sticky note','Use "password123"'], 1],
            ['A lesson is locked. What unlocks it?', ['Waiting a day','Completing the previous lesson','Asking in chat','Refreshing'], 1],
            ['During a quiz, switching tabs repeatedly will…', ['Do nothing','Add time','Lock the attempt','Skip questions'], 2],
            ['When is a certificate issued?', ['On enrolment','After all lessons + passed quiz','After login','Never'], 1],
            ['Who can archive a user account?', ['Any recruit','Trainer','Admin','Nobody'], 2],
        ];
        foreach ($questions as $i => [$prompt, $options, $correct]) {
            Question::firstOrCreate(['quiz_id' => $quiz->id, 'prompt' => $prompt], [
                'options' => $options, 'correct_option_index' => $correct, 'sort_order' => $i + 1]);
        }

        app(ProgressService::class)->enroll($recruit, $course);
    }
}
