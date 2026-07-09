<?php
/**
 * Programmatic Loops Video Uploader
 *
 * Usage (after deploying to container):
 *   docker cp /path/to/video.mp4 loops-app:/var/www/html/storage/app/public/videos/{fname}
 *   docker exec loops-app php /var/www/html/artisan_loop_upload.php {fname} "Caption"
 *
 * Deploy:
 *   docker cp this_file.php loops-app:/var/www/html/artisan_loop_upload.php
 *
 * Fields set:
 *   profile_id, vid (full filename), caption, status=2, visibility=1,
 *   is_local=1, is_adult=1, has_audio=1
 */
require '/var/www/html/vendor/autoload.php';
$app = require '/var/www/html/bootstrap/app.php';
$kernel = $app->make(Illuminate\Contracts\Console\Kernel::class);
$kernel->bootstrap();

$fname   = $argv[1] ?? null;
$caption = $argv[2] ?? '';
if (!$fname) { echo "ERROR: filename required\n"; exit(1); }

$v = new App\Models\Video();
$v->profile_id  = 280817193543094273;  // adjust to your admin user's profile_id
$v->vid         = $fname;
$v->caption     = $caption;
$v->status      = 2;
$v->visibility  = 1;
$v->is_local    = 1;
$v->is_adult    = 1;
$v->has_audio   = 1;
$v->save();
echo "OK:" . $v->id;
