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
<div class="card"><h2>Learners who need attention</h2>
<p class="muted">Completion risk from pace, inactivity and failed quiz attempts — with reasons, riskiest first.</p>
@forelse($courseAnalytics as $ca)
<h3>{{ $ca['course']['title'] }}
<span class="muted">{{ $ca['learners'] }} learners · average progress
{{ $ca['average_progress_percent'] ?? '—' }}% · {{ $ca['at_risk_count'] }} at risk</span></h3>
@forelse($ca['at_risk_learners'] as $learner)
<p><span class="badge {{ $learner['level'] === 'critical' || $learner['level'] === 'high' ? 'failed' : 'locked' }}">
{{ $learner['level'] }} risk · {{ $learner['risk_score'] }}/100</span>
<strong>{{ $learner['name'] }}</strong> — {{ $learner['progress_percent'] }}% complete<br>
<span class="muted">{{ implode(' · ', $learner['reasons']) }}</span></p>
@empty<p class="muted">No at-risk learners in this course. 🎉</p>@endforelse
@foreach($ca['quizzes'] as $quiz)
<p class="muted">Quiz “{{ $quiz['title'] }}”: pass rate
{{ $quiz['pass_rate_pct'] === null ? 'no graded attempts yet' : $quiz['pass_rate_pct'].'%' }}
@if($quiz['hardest_questions']) · hardest question
{{ $quiz['hardest_questions'][0]['correct_rate_pct'] }}% correct
({{ $quiz['hardest_questions'][0]['answers'] }} answers{{ $quiz['hardest_questions'][0]['low_sample'] ? ', small sample' : '' }})
@endif</p>
@endforeach
@empty<p class="muted">Create a course to see learner analytics here.</p>@endforelse</div>
<div class="card"><h2>Recent enrolments</h2>
<div class="table-wrap"><table><thead><tr><th scope="col">Recruit</th><th scope="col">Course</th><th scope="col">Status</th></tr></thead><tbody>
@forelse($enrollments as $e)<tr><td>{{ $e->user->name }}</td><td>{{ $e->course->title }}</td>
<td><span class="badge">{{ $e->status->value }}</span></td></tr>
@empty<tr><td colspan="3" class="muted">None yet.</td></tr>@endforelse</tbody></table></div></div>
<div class="card"><h2>Recent quiz attempts</h2>
<div class="table-wrap"><table><thead><tr><th scope="col">Recruit</th><th scope="col">Quiz</th><th scope="col">Status</th><th scope="col">Score</th></tr></thead><tbody>
@forelse($attempts as $a)<tr><td>{{ $a->user->name }}</td><td>{{ $a->quiz->title }}</td>
<td><span class="badge {{ $a->status->value }}">{{ $a->status->value }}</span></td><td>{{ $a->score ?? '—' }}</td></tr>
@empty<tr><td colspan="4" class="muted">None yet.</td></tr>@endforelse</tbody></table></div></div>
@endsection
