@extends('layouts.app')
@section('title', 'Trainer dashboard')
@section('content')
<h1>Trainer dashboard</h1>
<div class="card"><h2>My courses</h2>
@forelse($courses as $course)
<p><a href="{{ route('courses.show', $course) }}">{{ $course->title }}</a>
<span class="muted">{{ $course->modules_count }} modules · {{ $course->enrollments_count }} enrolments ·
{{ $course->is_published ? 'published' : 'draft' }}</span></p>
@empty<p class="muted">No courses yet.</p>@endforelse</div>
<div class="card"><h2>Recent enrolments</h2>
<table><tr><th>Recruit</th><th>Course</th><th>Status</th></tr>
@forelse($enrollments as $e)<tr><td>{{ $e->user->name }}</td><td>{{ $e->course->title }}</td>
<td><span class="badge">{{ $e->status->value }}</span></td></tr>
@empty<tr><td colspan="3" class="muted">None yet.</td></tr>@endforelse</table></div>
<div class="card"><h2>Recent quiz attempts</h2>
<table><tr><th>Recruit</th><th>Quiz</th><th>Status</th><th>Score</th></tr>
@forelse($attempts as $a)<tr><td>{{ $a->user->name }}</td><td>{{ $a->quiz->title }}</td>
<td><span class="badge {{ $a->status->value }}">{{ $a->status->value }}</span></td><td>{{ $a->score ?? '—' }}</td></tr>
@empty<tr><td colspan="4" class="muted">None yet.</td></tr>@endforelse</table></div>
@endsection
