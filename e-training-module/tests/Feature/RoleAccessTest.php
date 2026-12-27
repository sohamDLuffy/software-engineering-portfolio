<?php
namespace Tests\Feature;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;
class RoleAccessTest extends TestCase
{
    use RefreshDatabase;
    public function test_each_role_reaches_only_its_dashboard(): void
    {
        $admin = User::factory()->admin()->create();
        $trainer = User::factory()->trainer()->create();
        $recruit = User::factory()->create();
        $this->actingAs($admin)->get(route('admin.dashboard'))->assertOk();
        $this->actingAs($admin)->get(route('recruit.dashboard'))->assertForbidden();
        $this->actingAs($trainer)->get(route('trainer.dashboard'))->assertOk();
        $this->actingAs($trainer)->get(route('admin.dashboard'))->assertForbidden();
        $this->actingAs($recruit)->get(route('recruit.dashboard'))->assertOk();
        $this->actingAs($recruit)->get(route('admin.users.index'))->assertForbidden();
    }
    public function test_guest_is_redirected_to_login(): void
    {
        $this->get(route('courses.index'))->assertRedirect(route('login'));
    }
}
