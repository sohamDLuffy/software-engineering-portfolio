<?php
namespace App\Http\Middleware;
use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;
use Symfony\Component\HttpFoundation\Response;
/** Archived users keep their records but cannot use the platform. */
class EnsureNotArchived
{
    public function handle(Request $request, Closure $next): Response
    {
        if ($request->user()?->is_archived) {
            Auth::logout();
            $request->session()->invalidate();
            return redirect()->route('login')
                ->withErrors(['email' => 'This account has been archived. Contact an administrator.']);
        }
        return $next($request);
    }
}
