<?php
namespace App\Http\Requests;
use Illuminate\Foundation\Http\FormRequest;
class StoreMediaRequest extends FormRequest
{
    public function authorize(): bool { return $this->user()?->isAdmin() || $this->user()?->isTrainer(); }
    public function rules(): array
    {
        $mimes = implode(',', array_merge(
            config('etraining.media.video_mimes'), config('etraining.media.photo_mimes')));
        return [
            'kind' => ['required','in:video,photo'],
            'file' => ['required','file','mimes:'.$mimes,'max:'.config('etraining.media.max_kb')],
        ];
    }
}
