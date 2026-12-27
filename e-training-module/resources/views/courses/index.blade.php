@extends('layouts.app')
@section('title', 'Courses')
@section('content')
<h1>Courses</h1>
<div class="grid">
@forelse($courses as $course)
<div class="card"><h2><a href="{{ route('courses.show', $course) }}">{{ $course->title }}</a></h2>
<p class="muted">{{ $course->description }}</p>
<p><span class="badge">{{ $course->modules_count }} modules</span>
@if(!$course->is_published)<span class="badge locked">draft</span>@endif</p></div>
@empty<p class="muted">No courses available.</p>@endforelse
</div>
@if(auth()->user()->isAdmin() || auth()->user()->isTrainer())
<div class="card"><h2>Create course</h2>
<form method="POST" action="{{ route('courses.store') }}">@csrf
<label>Title <input name="title" required></label>
<label>Slug <input name="slug" required placeholder="new-recruit-onboarding"></label>
<label>Description <textarea name="description"></textarea></label>
<label>Passing score <input type="number" name="passing_score" value="70" min="1" max="100"></label>
<label><input type="checkbox" name="is_published" value="1" style="width:auto"> Published</label><br><br>
<button class="btn">Create course</button></form></div>
@endif
@endsection
