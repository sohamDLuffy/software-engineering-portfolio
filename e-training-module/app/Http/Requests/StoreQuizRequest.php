<?php
namespace App\Http\Requests;
use Illuminate\Foundation\Http\FormRequest;
class StoreQuizRequest extends FormRequest
{
    public function authorize(): bool { return $this->user()?->isAdmin() || $this->user()?->isTrainer(); }
    public function rules(): array
    {
        return [
            'course_id' => ['required','exists:courses,id'],
            'module_id' => ['nullable','exists:modules,id'],
            'title' => ['required','string','max:255'],
            'passing_score' => ['nullable','integer','min:1','max:100'],
            'time_limit_minutes' => ['nullable','integer','min:1'],
            'randomise_questions' => ['boolean'],
            'max_attempts' => ['nullable','integer','min:1'],
            'tab_switch_limit' => ['nullable','integer','min:0'],
        ];
    }
}
