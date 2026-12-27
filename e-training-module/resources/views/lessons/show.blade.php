@extends('layouts.app')
@section('title', $lesson->title)
@section('body-attrs', 'data-tab-guard data-endpoint="'.route('tab-switch.store').'"')
@section('content')
<p class="muted"><a href="{{ route('courses.show', $lesson->module->course) }}">{{ $lesson->module->course->title }}</a>
/ {{ $lesson->module->title }}</p>
<div class="card"><h1>{{ $lesson->title }}</h1>
@if($lesson->mediaAsset && $lesson->type->value === 'video')
  <video src="{{ $lesson->mediaAsset->url() }}" controls style="width:100%"></video>
@elseif($lesson->mediaAsset && $lesson->type->value === 'photo')
  <img src="{{ $lesson->mediaAsset->url() }}" alt="{{ $lesson->title }}" style="width:100%;border-radius:10px">
@endif
@if($lesson->body)<p>{{ $lesson->body }}</p>@endif
@if(auth()->user()->isRecruit())
<form method="POST" action="{{ route('lessons.complete', $lesson) }}">@csrf
<button class="btn">Mark complete &amp; unlock next lesson</button></form>
@endif
</div>
@endsection
