<?php
namespace App\Http\Requests;
use Illuminate\Foundation\Http\FormRequest;
class SubmitQuizRequest extends FormRequest
{
    public function authorize(): bool { return $this->user() !== null; }
    public function rules(): array
    {
        return [
            'answers' => ['nullable','array'],
            'answers.*' => ['nullable','integer','min:0','max:10'],
        ];
    }
}
