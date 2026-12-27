@extends('layouts.app')
@section('title', 'E-Training Module')
@section('content')
<div class="card">
  <h1>Internal eLearning for new-recruit onboarding</h1>
  <p class="muted">Role-based dashboards for Admin, Trainer and Recruit · sequential module locking ·
     randomised quizzes with tab-switch prevention · certification workflows.</p>
  <p><a class="btn" href="{{ route('login') }}">Log in</a>
     <a class="btn secondary" href="{{ route('courses.index') }}">Browse courses</a></p>
  <p class="muted">Demo logins after seeding: admin@demo.test / trainer@demo.test / recruit@demo.test (password: <code>password</code>).</p>
</div>
@endsection
