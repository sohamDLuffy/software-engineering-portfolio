<?php
namespace App\Http\Requests;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;
class StoreCourseRequest extends FormRequest
{
    public function authorize(): bool { return ($this->user()?->isAdmin() || $this->user()?->isTrainer()) ?? false; }
    public function rules(): array
    {
        return [
            'title' => ['required','string','max:255'],
            'slug' => ['required','string','max:255','alpha_dash', Rule::unique('courses','slug')->ignore($this->route('course'))],
            'description' => ['nullable','string'],
            'is_published' => ['boolean'],
            'passing_score' => ['nullable','integer','min:1','max:100'],
        ];
    }
}
