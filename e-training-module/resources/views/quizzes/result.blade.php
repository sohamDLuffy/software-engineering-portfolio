@extends('layouts.app')
@section('title', 'Quiz result')
@section('content')
<div class="card">
<h1>{{ $quiz->title }} — result</h1>
<p><span class="badge {{ $attempt->status->value }}">{{ $attempt->status->value }}</span>
@if($attempt->score !== null)<strong>{{ $attempt->score }}%</strong> (pass mark {{ $quiz->passing_score }}%)@endif</p>
<p class="muted">Tab switches recorded: {{ $attempt->tab_switch_count }}</p>
@foreach($attempt->answers as $answer)
<p>{{ $answer->is_correct ? '✓' : '✗' }} {{ $answer->question->prompt }}
@if($answer->question->explanation)<br><span class="muted">{{ $answer->question->explanation }}</span>@endif</p>
@endforeach
<p><a class="btn secondary" href="{{ route('courses.show', $quiz->course) }}">Back to course</a>
<a class="btn secondary" href="{{ route('certificates.index') }}">My certificates</a></p>
</div>
@endsection
