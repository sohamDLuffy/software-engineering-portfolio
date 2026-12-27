<?php
namespace App\Http\Controllers\Admin;
use App\Http\Controllers\Controller;
use App\Http\Requests\ArchiveUserRequest;
use App\Models\AuditLog;
use App\Models\User;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;
/** User archiving: records are retained, access is revoked. */
class UserController extends Controller
{
    public function index(Request $request): View
    {
        $users = User::query()
            ->when($request->query('status') === 'archived', fn ($q) => $q->archived())
            ->when($request->query('status') === 'active', fn ($q) => $q->active())
            ->orderBy('name')->paginate(25);
        return view('admin.users.index', compact('users'));
    }
    public function archive(ArchiveUserRequest $request, User $user): RedirectResponse
    {
        $this->authorize('archive', $user);
        $user->update(['is_archived' => true, 'archived_at' => now(), 'archived_by' => $request->user()->id]);
        $user->tokens()->delete(); // revoke API tokens; web login is blocked by middleware
        AuditLog::record($request->user(), 'user.archived', $user, ['reason' => $request->input('reason')]);
        return back()->with('status', $user->name.' archived. Records retained, login disabled.');
    }
    public function restore(Request $request, User $user): RedirectResponse
    {
        $this->authorize('restore', $user);
        $user->update(['is_archived' => false, 'archived_at' => null, 'archived_by' => null]);
        AuditLog::record($request->user(), 'user.restored', $user);
        return back()->with('status', $user->name.' restored.');
    }
}
