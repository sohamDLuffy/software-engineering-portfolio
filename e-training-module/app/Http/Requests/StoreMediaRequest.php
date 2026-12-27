<?php
namespace App\Http\Requests;
use Illuminate\Foundation\Http\FormRequest;
class StoreMediaRequest extends FormRequest
{
    public function authorize(): bool { return ($this->user()?->isAdmin() || $this->user()?->isTrainer()) ?? false; }
    public function rules(): array
    {
        // The file type must match the declared kind: previously a photo
        // could be stored as kind=video (union of both mime lists).
        $mimes = implode(',', $this->input('kind') === 'photo'
            ? config('etraining.media.photo_mimes')
            : config('etraining.media.video_mimes'));
        return [
            'kind' => ['required','in:video,photo'],
            'file' => ['required','file','mimes:'.$mimes,'max:'.config('etraining.media.max_kb')],
        ];
    }
}
