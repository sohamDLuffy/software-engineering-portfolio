<?php
use Illuminate\Support\Facades\Schedule;
// Housekeeping example: prune audit logs older than a year (see AuditLog).
Schedule::command('model:prune')->daily();
