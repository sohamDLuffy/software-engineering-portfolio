<?php
namespace App\Http\Controllers\Admin;
use App\Http\Controllers\Controller;
use App\Http\Requests\StoreMediaRequest;
use App\Models\AuditLog;
use App\Models\MediaAsset;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Storage;
use Illuminate\View\View;
/** Admin CMS: video/photo upload for lessons. */
class MediaController extends Controller
{
    public function index(): View
    {
        return view('admin.media.index', [
            'assets' => MediaAsset::with('uploader')->latest()->paginate(24),
        ]);
    }
    public function store(StoreMediaRequest $request): RedirectResponse
    {
        $file = $request->file('file');
        $path = $file->store('media/'.$request->input('kind'), 'public');
        $asset = MediaAsset::create([
            'uploaded_by' => $request->user()->id,
            'kind' => $request->input('kind'),
            'original_name' => $file->getClientOriginalName(),
            'path' => $path,
            'mime_type' => $file->getMimeType(),
            'size_bytes' => $file->getSize(),
        ]);
        AuditLog::record($request->user(), 'media.uploaded', $asset);
        return back()->with('status', 'Media uploaded: '.$asset->original_name);
    }
    public function destroy(Request $request, MediaAsset $media): RedirectResponse
    {
        AuditLog::record($request->user(), 'media.deleted', $media,
            ['original_name' => $media->original_name]);
        Storage::disk('public')->delete($media->path);
        $media->delete();
        return back()->with('status', 'Media deleted.');
    }
}
