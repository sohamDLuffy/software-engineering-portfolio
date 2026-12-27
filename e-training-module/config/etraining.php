<?php
return [
    // Tab switches tolerated during a quiz before the attempt is locked.
    'tab_switch_limit' => (int) env('ETRAINING_TAB_SWITCH_LIMIT', 3),
    'default_passing_score' => (int) env('ETRAINING_DEFAULT_PASSING_SCORE', 70),
    'certificate_prefix' => env('ETRAINING_CERTIFICATE_PREFIX', 'ET'),
    // MIME types the admin CMS accepts for lesson media.
    'media' => [
        'video_mimes' => ['mp4', 'webm'],
        'photo_mimes' => ['jpg', 'jpeg', 'png', 'webp'],
        'max_kb' => 51200, // 50 MB
    ],
];
