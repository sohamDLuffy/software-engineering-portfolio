<?php
namespace App\Http\Requests;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;
class StoreQuizRequest extends FormRequest
{
    public function authorize(): bool { return ($this->user()?->isAdmin() || $this->user()?->isTrainer()) ?? false; }
    public function rules(): array
    {
        return [
            'course_id' => ['required','exists:courses,id'],
            // A module from a different course would corrupt the curriculum tree.
            'module_id' => ['nullable', Rule::exists('modules', 'id')
                ->where('course_id', $this->input('course_id'))],
            'title' => ['required','string','max:255'],
            'passing_score' => ['nullable','integer','min:1','max:100'],
            'time_limit_minutes' => ['nullable','integer','min:1'],
            'randomise_questions' => ['boolean'],
            'max_attempts' => ['nullable','integer','min:1'],
            'tab_switch_limit' => ['nullable','integer','min:0'],
        ];
    }
}
