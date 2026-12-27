<?php
namespace App\Http\Requests;
use Illuminate\Foundation\Http\FormRequest;
class ArchiveUserRequest extends FormRequest
{
    public function authorize(): bool { return $this->user()?->isAdmin(); }
    public function rules(): array { return ['reason' => ['nullable','string','max:500']]; }
}
