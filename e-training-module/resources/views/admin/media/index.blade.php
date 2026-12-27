@extends('layouts.app')
@section('title', 'Media CMS')
@section('content')
<h1>Media CMS — video / photo upload</h1>
<div class="card"><h2>Upload lesson media</h2>
<form method="POST" action="{{ route('admin.media.store') }}" enctype="multipart/form-data">
@csrf
<label>Kind <select name="kind"><option value="video">Video (mp4/webm)</option><option value="photo">Photo (jpg/png/webp)</option></select></label>
<label>File <input type="file" name="file" required></label>
<button class="btn" type="submit">Upload</button>
</form></div>
<div class="grid">
@forelse($assets as $asset)
<div class="card">
  @if($asset->isVideo())<video src="{{ $asset->url() }}" controls style="width:100%"></video>
  @else<img src="{{ $asset->url() }}" alt="{{ $asset->original_name }}" style="width:100%;border-radius:8px">@endif
  <p><strong>{{ $asset->original_name }}</strong><br>
  <span class="muted">{{ $asset->kind }} · {{ number_format($asset->size_bytes/1024) }} KB · by {{ $asset->uploader->name }}</span></p>
  <form method="POST" action="{{ route('admin.media.destroy', $asset) }}">@csrf @method('DELETE')
  <button class="btn danger">Delete</button></form>
</div>
@empty<p class="muted">No media uploaded yet.</p>@endforelse
</div>{{ $assets->links() }}
@endsection
