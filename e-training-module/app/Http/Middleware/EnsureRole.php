<?php
namespace App\Http\Middleware;
use App\Enums\UserRole;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;
/** Usage: ->middleware('role:admin') or 'role:admin,trainer'. */
class EnsureRole
{
    public function handle(Request $request, Closure $next, string ...$roles): Response
    {
        $user = $request->user();
        abort_if($user === null, 401);
        $allowed = array_map(fn ($r) => UserRole::from($r), $roles);
        abort_unless(in_array($user->role, $allowed, true), 403, 'This area is restricted to: '.implode(', ', $roles));
        return $next($request);
    }
}
