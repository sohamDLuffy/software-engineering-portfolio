<?php
namespace App\Enums;
enum AttemptStatus: string { case InProgress = 'in_progress'; case Submitted = 'submitted'; case Passed = 'passed'; case Failed = 'failed'; case Locked = 'locked'; }
