<?php
declare(strict_types=1);

require __DIR__ . '/config.php';

// Session tersimpan di MySQL (bukan file lokal) supaya login tetap valid
// ketika Load Balancer mengarahkan request ke instance web yang berbeda.
final class DbSessionHandler implements SessionHandlerInterface
{
    public function open(string $path, string $name): bool
    {
        return true;
    }

    public function close(): bool
    {
        return true;
    }

    public function read(string $id): string|false
    {
        $st = db()->prepare('SELECT data FROM sessions WHERE id = ?');
        $st->execute([$id]);
        $row = $st->fetch();
        return $row ? $row['data'] : '';
    }

    public function write(string $id, string $data): bool
    {
        db()->prepare(
            'INSERT INTO sessions (id, data, updated_at) VALUES (?, ?, NOW())
             ON DUPLICATE KEY UPDATE data = VALUES(data), updated_at = NOW()'
        )->execute([$id, $data]);
        return true;
    }

    public function destroy(string $id): bool
    {
        db()->prepare('DELETE FROM sessions WHERE id = ?')->execute([$id]);
        return true;
    }

    public function gc(int $max_lifetime): int|false
    {
        // Placeholder dikirim sebagai string oleh PDO; INTERVAL butuh literal integer.
        // $max_lifetime berasal dari php.ini (int), aman diinterpolasi.
        $st = db()->query('DELETE FROM sessions WHERE updated_at < (NOW() - INTERVAL ' . (int)$max_lifetime . ' SECOND)');
        return $st->rowCount();
    }
}

session_set_save_handler(new DbSessionHandler(), true);
session_name('LABSESSID');
session_start();

require __DIR__ . '/layout.php';
