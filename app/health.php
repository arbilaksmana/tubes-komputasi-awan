<?php
declare(strict_types=1);
require __DIR__ . '/config.php';

// Endpoint ringan untuk pengecekan LB / pengujian failover.
header('Content-Type: application/json');
try {
    db()->query('SELECT 1');
    echo json_encode(['status' => 'ok', 'instance' => INSTANCE_ID, 'db' => 'up']);
} catch (Throwable $e) {
    http_response_code(503);
    echo json_encode(['status' => 'error', 'instance' => INSTANCE_ID, 'db' => 'down']);
}
