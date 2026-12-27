@extends('layouts.app')
@section('title', 'Log in')
@section('content')
<div class="card" style="max-width:440px;margin:40px auto">
  <h1>Log in</h1>
  <form method="POST" action="{{ route('login') }}">
    @csrf
    <label>Email <input type="email" name="email" value="{{ old('email') }}" required autofocus></label>
    <label>Password <input type="password" name="password" required></label>
    <label><input type="checkbox" name="remember" style="width:auto"> Remember me</label><br><br>
    <button class="btn" type="submit">Log in</button>
  </form>
</div>
@endsection
