<?php
/**
 * Loops AI Commerce — Test Video Creator
 * 
 * Run this on the loops-app container to create a test video
 * linked to a product and dispatch AI detection.
 * 
 * Usage:
 *   docker cp /path/to/test-video.mp4 loops-app:/var/www/html/storage/app/public/videos/
 *   docker cp scripts/test-video-create.php loops-app:/var/www/html/
 *   docker exec loops-app php /var/www/html/test-video-create.php
 *   docker exec loops-app rm /var/www/html/test-video-create.php
 */

require_once __DIR__ . '/vendor/autoload.php';
$app = require_once __DIR__ . '/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

use App\Models\Profile;
use App\Models\Video;
use App\Models\Product;
use App\Models\ProductVideo;
use App\Jobs\Video\DetectVideoProductsJob;

// Get first profile
$profile = Profile::first();
if (!$profile) {
    echo "ERROR: No profile found\n";
    exit(1);
}
echo "Profile: {$profile->id} ({$profile->username})\n";

// Find the test video file
$srcPath = storage_path('app/public/videos/test-video.mp4');
if (!file_exists($srcPath)) {
    echo "ERROR: test-video.mp4 not found in storage/app/public/videos/\n";
    echo "Upload it first with: docker cp /your/video.mp4 loops-app:/var/www/html/storage/app/public/videos/test-video.mp4\n";
    exit(1);
}

// Generate unique video ID
$vid = 'test_' . time();
$destPath = storage_path('app/public/videos/' . $vid . '.mp4');
@copy($srcPath, $destPath);

// Create Video record
$video = Video::create([
    'profile_id' => $profile->id,
    'vid' => $vid,
    'status' => 1,
    'visibility' => 1,
    'duration' => 5,
    'size_kb' => filesize($destPath) / 1024,
    'caption' => 'AI Commerce Test Video',
    'is_local' => true,
    'uri' => '/storage/videos/' . $vid . '.mp4',
    'has_audio' => 1,
    'has_thumb' => 0,
    'has_processed' => 1,
    'is_approved' => 1,
    'is_sensitive' => false,
    'views' => 0,
    'likes' => 0,
    'comments' => 0,
    'shares' => 0,
]);
echo "Video created: ID={$video->id}, vid={$video->vid}\n";

// Link to first active Product
$product = Product::where('status', 'active')->first();
if ($product) {
    ProductVideo::create([
        'product_id' => $product->id,
        'video_id' => $video->id,
        'detection_method' => 'manual',
        'timestamp_start' => 0,
        'timestamp_end' => 5,
    ]);
    echo "Linked Product #{$product->id} -> Video #{$video->id}\n";
}

echo "\nDONE! Video: /storage/videos/{$vid}.mp4\n";
