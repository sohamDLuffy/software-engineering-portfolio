<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="csrf-token" content="{{ csrf_token() }}">
<title>@yield('title', 'E-Training Module')</title>
{{-- Inline the small stylesheet so the app renders before any asset build. --}}
<style>{!! file_get_contents(resource_path('css/app.css')) !!}</style>
</head>
<body @yield('body-attrs')>
<a class="skip-link" href="#main">Skip to content</a>
<header class="topbar">
  <a class="brand" href="{{ route('welcome') }}">E-Training Module</a>
  @auth
  <nav aria-label="Primary">
    <a href="{{ route(auth()->user()->role->dashboardRoute()) }}">Dashboard</a>
    <a href="{{ route('courses.index') }}">Courses</a>
    <a href="{{ route('certificates.index') }}">Certificates</a>
    @if(auth()->user()->isAdmin())
      <a href="{{ route('admin.users.index') }}">Users</a>
      <a href="{{ route('admin.media.index') }}">Media CMS</a>
    @endif
  </nav>
  <span class="spacer"></span>
  <span>{{ auth()->user()->name }} <span class="badge">{{ auth()->user()->role->label() }}</span></span>
  <form method="POST" action="{{ route('logout') }}">@csrf<button class="btn secondary" type="submit">Log out</button></form>
  @else
  <span class="spacer"></span><a href="{{ route('login') }}" style="color:#fff">Log in</a>
  @endauth
</header>
<main class="wrap" id="main">
  @if(session('status'))<div class="alert" role="status">{{ session('status') }}</div>@endif
  @if($errors->any())<div class="error" role="alert"><ul>@foreach($errors->all() as $e)<li>{{ $e }}</li>@endforeach</ul></div>@endif
  @yield('content')
</main>
<script>{!! file_get_contents(resource_path('js/tab-switch-guard.js')) !!}</script>
</body>
</html>
