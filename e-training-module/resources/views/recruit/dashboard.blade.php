@extends('layouts.app')
@section('title', 'My training')
@section('content')
<h1>My training</h1>
@forelse($enrollments as $enrollment)
<div class="card">
  <h2><a href="{{ route('courses.show', $enrollment->course) }}">{{ $enrollment->course->title }}</a>
  <span class="badge">{{ $enrollment->status->value }}</span></h2>
  <div class="progress" role="progressbar" aria-valuemin="0" aria-valuemax="100"
       aria-valuenow="{{ $enrollment->progress_percent }}"
       aria-label="{{ $enrollment->course->title }} progress">
    <div style="width:{{ $enrollment->progress_percent }}%"></div></div>
  <p class="muted">{{ $enrollment->progress_percent }}% complete ·
  {{ $enrollment->next_step['completed_lessons'] }} of {{ $enrollment->next_step['total_lessons'] }} lessons</p>
  <p><strong>Next step:</strong> {{ $enrollment->next_step['message'] }}
  @if($enrollment->next_step['type'] === 'lesson')
    <a class="btn secondary" href="{{ route('lessons.show', $enrollment->next_step['lesson']['id']) }}">Continue</a>
  @endif</p>
  @if($enrollment->missing)
    <p class="muted">For your certificate: {{ implode(' ', $enrollment->missing) }}</p>
  @elseif($enrollment->status->value !== 'certified')
    <form method="POST" action="{{ route('certificates.claim') }}">@csrf
    <input type="hidden" name="enrollment_id" value="{{ $enrollment->id }}">
    <button class="btn">Claim certificate</button></form>
  @endif
</div>
@empty<p class="muted">You are not enrolled in any course yet.</p>@endforelse
@if($availableCourses->isNotEmpty())
<div class="card"><h2>Available courses</h2>
@foreach($availableCourses as $course)
<p><strong>{{ $course->title }}</strong> — {{ $course->description }}
<form method="POST" action="{{ route('courses.enroll', $course) }}" style="display:inline">@csrf
<button class="btn secondary">Enrol</button></form></p>
@endforeach</div>@endif
@if($certificates->isNotEmpty())
<div class="card"><h2>My certificates</h2>
@foreach($certificates as $c)<p><a href="{{ route('certificates.show', $c) }}">{{ $c->certificate_number }}</a>
— {{ $c->course->title }}</p>@endforeach</div>@endif
@endsection
