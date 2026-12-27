@extends('layouts.app')
@section('title', 'Certificate '.$certificate->certificate_number)
@section('content')
<div class="cert">
  <p class="muted">E-Training Module · Certificate of Completion</p>
  <h1>{{ $certificate->user->name }}</h1>
  <p>has completed</p>
  <h2>{{ $certificate->course->title }}</h2>
  <p>Issued {{ $certificate->issued_at->format('d F Y') }}</p>
  <p><strong>{{ $certificate->certificate_number }}</strong></p>
  @if($certificate->isRevoked())<p><span class="badge failed">REVOKED</span></p>@endif
  <p class="muted">Verify at {{ route('certificates.verify', $certificate) }}</p>
  <button class="btn secondary" onclick="window.print()">Print / save PDF</button>
</div>
@endsection
