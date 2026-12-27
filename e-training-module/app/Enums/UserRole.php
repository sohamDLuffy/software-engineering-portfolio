<?php
namespace App\Enums;
enum UserRole: string
{
    case Admin = 'admin';
    case Trainer = 'trainer';
    case Recruit = 'recruit';
    public function label(): string { return ucfirst($this->value); }
    public function dashboardRoute(): string { return $this->value.'.dashboard'; }
}
