<?php
use Illuminate\Database\Migrations\Migration;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;

/**
 * Enforce at most one non-revoked certificate per enrollment at the
 * database level. The original unique(enrollment_id, revoked_at) cannot
 * do this: NULL revoked_at values compare as distinct in both MySQL
 * and SQLite, so duplicate active certificates were allowed.
 * CertificationService also locks the enrollment row when issuing.
 */
return new class extends Migration {
    public function up(): void
    {
        $driver = Schema::getConnection()->getDriverName();
        if ($driver === 'sqlite') {
            DB::statement(
                'CREATE UNIQUE INDEX certificates_active_enrollment_unique
                 ON certificates (enrollment_id) WHERE revoked_at IS NULL'
            );
        } elseif ($driver === 'mysql') {
            // MySQL has no partial indexes; a generated column that is
            // NULL for revoked rows gives the same semantics under UNIQUE.
            DB::statement(
                'ALTER TABLE certificates
                 ADD COLUMN active_enrollment_id BIGINT UNSIGNED
                 GENERATED ALWAYS AS (IF(revoked_at IS NULL, enrollment_id, NULL)) STORED,
                 ADD UNIQUE INDEX certificates_active_enrollment_unique (active_enrollment_id)'
            );
        }
        // Other drivers: service-level locking still applies.
    }

    public function down(): void
    {
        $driver = Schema::getConnection()->getDriverName();
        if ($driver === 'sqlite') {
            DB::statement('DROP INDEX IF EXISTS certificates_active_enrollment_unique');
        } elseif ($driver === 'mysql') {
            DB::statement(
                'ALTER TABLE certificates
                 DROP INDEX certificates_active_enrollment_unique,
                 DROP COLUMN active_enrollment_id'
            );
        }
    }
};
