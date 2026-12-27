@extends('layouts.app')
@section('title', 'Users')
@section('content')
<h1>Users</h1>
<p><a href="{{ route('admin.users.index', ['status'=>'active']) }}">Active</a> ·
   <a href="{{ route('admin.users.index', ['status'=>'archived']) }}">Archived</a> ·
   <a href="{{ route('admin.users.index') }}">All</a></p>
<div class="card"><table>
<tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th></th></tr>
@foreach($users as $user)
<tr><td>{{ $user->name }}</td><td>{{ $user->email }}</td><td>{{ $user->role->label() }}</td>
<td>@if($user->is_archived)<span class="badge locked">archived {{ $user->archived_at?->format('d M Y') }}</span>@else<span class="badge completed">active</span>@endif</td>
<td>@if($user->is_archived)
  <form method="POST" action="{{ route('admin.users.restore', $user) }}">@csrf<button class="btn secondary">Restore</button></form>
@elseif(!$user->isAdmin() && $user->id !== auth()->id())
  <form method="POST" action="{{ route('admin.users.archive', $user) }}" onsubmit="return confirm('Archive {{ $user->name }}? Login will be disabled, records kept.')">@csrf<button class="btn danger">Archive</button></form>
@endif</td></tr>
@endforeach</table>{{ $users->links() }}</div>
@endsection
