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
            // API requests have no session; touching $request->session()
            // there throws. Answer JSON clients with 403 instead of a
            // redirect to the login page.
            if ($request->expectsJson() || $request->is('api/*')) {
                return response()->json(
                    ['message' => 'This account has been archived. Contact an administrator.'],
                    403
                );
            }
            Auth::logout();
            if ($request->hasSession()) {
                $request->session()->invalidate();
                $request->session()->regenerateToken();
            }
            return redirect()->route('login')
                ->withErrors(['email' => 'This account has been archived. Contact an administrator.']);
        }
        return $next($request);
    }
}
