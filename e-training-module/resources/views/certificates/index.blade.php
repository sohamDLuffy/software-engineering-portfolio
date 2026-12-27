@extends('layouts.app')
@section('title', 'Certificates')
@section('content')
<h1>Certificates</h1>
<div class="card"><table><tr><th>Number</th><th>Course</th><th>Issued</th><th></th></tr>
@forelse($certificates as $c)
<tr><td>{{ $c->certificate_number }}</td><td>{{ $c->course->title }}</td>
<td>{{ $c->issued_at->format('d M Y') }}@if($c->isRevoked()) <span class="badge failed">revoked</span>@endif</td>
<td><a href="{{ route('certificates.show', $c) }}">View</a></td></tr>
@empty<tr><td colspan="4" class="muted">No certificates yet — complete a course and pass its quiz.</td></tr>@endforelse
</table>{{ $certificates->links() }}</div>
@endsection
