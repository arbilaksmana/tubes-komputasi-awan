<?php
declare(strict_types=1);

// Konfigurasi via environment supaya kode identik di Web-1 dan Web-2.
// Hanya INSTANCE_ID yang berbeda antar instance web.
// Apache SetEnv menaruh nilai di $_SERVER, bukan getenv() — baca keduanya.
function env_val(string $key, string $default): string
{
    $v = $_SERVER[$key] ?? getenv($key);
    return ($v === false || $v === null || $v === '') ? $default : (string)$v;
}

define('DB_HOST', env_val('DB_HOST', '127.0.0.1'));
define('DB_PORT', env_val('DB_PORT', '3306'));
define('DB_NAME', env_val('DB_NAME', 'labku'));
define('DB_USER', env_val('DB_USER', 'labapp'));
define('DB_PASS', env_val('DB_PASS', 'labapp-secret'));
define('INSTANCE_ID', env_val('INSTANCE_ID', '1'));

function db(): PDO
{
    static $pdo = null;
    if ($pdo === null) {
        $dsn = sprintf('mysql:host=%s;port=%s;dbname=%s;charset=utf8mb4', DB_HOST, DB_PORT, DB_NAME);
        $pdo = new PDO($dsn, DB_USER, DB_PASS, [
            PDO::ATTR_ERRMODE            => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
            PDO::ATTR_EMULATE_PREPARES   => false,
        ]);
    }
    return $pdo;
}

function csrf_token(): string
{
    if (empty($_SESSION['csrf'])) {
        $_SESSION['csrf'] = bin2hex(random_bytes(16));
    }
    return $_SESSION['csrf'];
}

function csrf_field(): string
{
    return '<input type="hidden" name="_csrf" value="' . csrf_token() . '">';
}

function csrf_check(): void
{
    if (!hash_equals($_SESSION['csrf'] ?? '', $_POST['_csrf'] ?? '')) {
        http_response_code(403);
        exit('CSRF token tidak valid. Kembali dan muat ulang halaman.');
    }
}

function e(?string $s): string
{
    return htmlspecialchars((string)$s, ENT_QUOTES, 'UTF-8');
}

function current_user(): ?array
{
    return $_SESSION['user'] ?? null;
}

function require_login(): void
{
    if (!current_user()) {
        header('Location: /login.php');
        exit;
    }
}

function redirect(string $to, ?string $flash = null): never
{
    if ($flash !== null) {
        $_SESSION['flash'] = $flash;
    }
    header('Location: ' . $to);
    exit;
}

function flash_take(): ?string
{
    $f = $_SESSION['flash'] ?? null;
    unset($_SESSION['flash']);
    return $f;
}

function fmt_tanggal(?string $d): string
{
    if (!$d) {
        return '-';
    }
    return date('d-m-Y', strtotime($d));
}
