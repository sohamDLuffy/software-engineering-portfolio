<?php
namespace App\Policies;
use App\Models\User;
class UserPolicy
{
    public function archive(User $actor, User $target): bool
    {
        return $actor->isAdmin() && $actor->id !== $target->id && ! $target->isAdmin();
    }
    public function restore(User $actor, User $target): bool { return $actor->isAdmin(); }
}
