@extends('layouts.app')
@section('title', $quiz->title)
@section('body-attrs', 'data-tab-guard data-quiz="1" data-attempt-id="'.$attempt->id.'" data-limit="'.$quiz->tab_switch_limit.'" data-endpoint="'.route('tab-switch.store').'"')
@section('content')
<h1>{{ $quiz->title }}</h1>
<p class="muted">Pass mark {{ $quiz->passing_score }}% ·
@if($quiz->time_limit_minutes){{ $quiz->time_limit_minutes }} minutes · @endif
questions are randomised per attempt · switching tabs more than {{ $quiz->tab_switch_limit }} times locks this attempt.</p>
<div id="quiz-lockout" class="lockout"><div>
  <h2>Attempt locked</h2>
  <p>Repeated tab switching was detected and this attempt has been locked server-side.</p>
  <p><a class="btn" href="{{ route('courses.show', $quiz->course) }}">Back to course</a></p>
</div></div>
<form id="quiz-form" method="POST" action="{{ route('quizzes.submit', [$quiz, $attempt]) }}">
@csrf
@foreach($questions as $i => $question)
<div class="card"><p><strong>Q{{ $i + 1 }}.</strong> {{ $question->prompt }}</p>
@foreach($question->options as $index => $option)
<label style="display:block;margin:8px 0">
<input type="radio" name="answers[{{ $question->id }}]" value="{{ $index }}" style="width:auto"> {{ $option }}
</label>
@endforeach</div>
@endforeach
<button class="btn" type="submit">Submit quiz</button>
</form>
@endsection
