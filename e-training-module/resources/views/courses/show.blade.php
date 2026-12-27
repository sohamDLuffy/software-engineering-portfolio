@extends('layouts.app')
@section('title', $course->title)
@section('content')
<h1>{{ $course->title }}</h1>
<p class="muted">{{ $course->description }}</p>
@if(!$enrollment && auth()->user()->isRecruit())
<form method="POST" action="{{ route('courses.enroll', $course) }}">@csrf
<button class="btn">Enrol in this course</button></form>
@endif
@foreach($course->modules as $module)
<div class="card"><h2>{{ $module->sort_order }}. {{ $module->title }}</h2>
@if($module->description)<p class="muted">{{ $module->description }}</p>@endif
<ol>
@foreach($module->lessons as $lesson)
@php $p = $progressByLesson->get($lesson->id); $status = $p?->status->value ?? 'locked'; @endphp
<li style="margin:10px 0">
  @if($status === 'locked' && auth()->user()->isRecruit())
    <span class="muted">{{ $lesson->title }}</span> <span class="badge locked">locked — finish the previous lesson</span>
  @else
    <a href="{{ route('lessons.show', $lesson) }}">{{ $lesson->title }}</a>
    <span class="badge {{ $status }}">{{ $status }}</span>
  @endif
  <span class="muted">({{ $lesson->type->value }})</span>
</li>
@endforeach
</ol></div>
@endforeach
@if($course->quizzes->isNotEmpty())
<div class="card"><h2>Quizzes</h2>
@foreach($course->quizzes as $quiz)
<p><strong>{{ $quiz->title }}</strong> <span class="muted">pass {{ $quiz->passing_score }}% ·
{{ $quiz->randomise_questions ? 'randomised order' : 'fixed order' }} ·
tab-switch limit {{ $quiz->tab_switch_limit }}</span>
<a class="btn secondary" href="{{ route('quizzes.show', $quiz) }}">Start / resume</a></p>
@endforeach</div>
@endif
@endsection
