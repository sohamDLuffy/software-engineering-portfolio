<?php
namespace Tests\Feature;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;
class UserArchivingTest extends TestCase
{
    use RefreshDatabase;
    public function test_admin_can_archive_and_restore_a_recruit(): void
    {
        $admin = User::factory()->admin()->create();
        $recruit = User::factory()->create();
        $this->actingAs($admin)->post(route('admin.users.archive', $recruit))->assertRedirect();
        $this->assertTrue($recruit->fresh()->is_archived);
        $this->assertNotNull($recruit->fresh()->archived_at);
        $this->assertDatabaseHas('audit_logs', ['action' => 'user.archived', 'subject_id' => $recruit->id]);
        $this->actingAs($admin)->post(route('admin.users.restore', $recruit))->assertRedirect();
        $this->assertFalse($recruit->fresh()->is_archived);
    }
    public function test_archived_user_cannot_log_in_and_records_are_kept(): void
    {
        $recruit = User::factory()->archived()->create(['email' => 'gone@demo.test']);
        $this->post(route('login'), ['email' => 'gone@demo.test', 'password' => 'password'])
            ->assertSessionHasErrors('email');
        $this->assertGuest();
        $this->assertDatabaseHas('users', ['id' => $recruit->id]); // archived, not deleted
    }
    public function test_recruit_cannot_archive_anyone(): void
    {
        $recruit = User::factory()->create();
        $other = User::factory()->create();
        $this->actingAs($recruit)->post(route('admin.users.archive', $other))->assertForbidden();
    }
}
