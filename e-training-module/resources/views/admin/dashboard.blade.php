@extends('layouts.app')
@section('title', 'Admin dashboard')
@section('content')
<h1>Admin dashboard</h1>
<div class="grid">
  @foreach(['Recruits'=>'recruits','Trainers'=>'trainers','Archived users'=>'archived','Courses'=>'courses','Certificates issued'=>'certificates','Tab-switch events'=>'tabSwitchEvents'] as $label=>$key)
  <div class="card"><div class="stat">{{ $stats[$key] }}</div><div class="muted">{{ $label }}</div></div>
  @endforeach
</div>
<div class="card"><h2>Recent quiz attempts</h2>
<table><tr><th>Recruit</th><th>Quiz</th><th>Status</th><th>Score</th><th>Tab switches</th></tr>
@forelse($recentAttempts as $a)
<tr><td>{{ $a->user->name }}</td><td>{{ $a->quiz->title }}</td>
<td><span class="badge {{ $a->status->value }}">{{ $a->status->value }}</span></td>
<td>{{ $a->score ?? '—' }}</td><td>{{ $a->tab_switch_count }}</td></tr>
@empty<tr><td colspan="5" class="muted">No attempts yet.</td></tr>@endforelse
</table></div>
<div class="card"><h2>Recent certificates</h2>
@forelse($recentCertificates as $c)
<p>{{ $c->certificate_number }} — {{ $c->user->name }} · {{ $c->course->title }}
   <span class="muted">{{ $c->issued_at->format('d M Y') }}</span></p>
@empty<p class="muted">None issued yet.</p>@endforelse
<p><a class="btn secondary" href="{{ route('admin.users.index') }}">Manage / archive users</a>
   <a class="btn secondary" href="{{ route('admin.media.index') }}">Media CMS</a></p></div>
@endsection
