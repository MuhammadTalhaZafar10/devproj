<?php

declare(strict_types=1);

namespace App\Repository;

use App\Database;
use App\User;
use PDO;

/**
 * Opaque bearer tokens. Only the SHA-256 hash of a token is stored.
 */
final class SessionRepository
{
    private const LIFETIME_SECONDS = 30 * 24 * 3600;

    public function __construct(private readonly Database $db)
    {
    }

    /**
     * Create a session and return the plain token (shown to the client once).
     */
    public function create(int $userId): string
    {
        $token = bin2hex(random_bytes(32));
        $now = time();
        $stmt = $this->db->pdo()->prepare(
            'INSERT INTO sessions (user_id, token_hash, created_at, expires_at) VALUES (:user, :hash, :created, :expires)'
        );
        $stmt->execute([
            'user' => $userId,
            'hash' => self::hash($token),
            'created' => gmdate('Y-m-d\TH:i:s\Z', $now),
            'expires' => gmdate('Y-m-d\TH:i:s\Z', $now + self::LIFETIME_SECONDS),
        ]);

        return $token;
    }

    public function findUser(string $token): ?User
    {
        $stmt = $this->db->pdo()->prepare(
            'SELECT u.id, u.name, u.email, u.password_hash
             FROM sessions s JOIN users u ON u.id = s.user_id
             WHERE s.token_hash = :hash AND s.expires_at > :now'
        );
        $stmt->execute(['hash' => self::hash($token), 'now' => gmdate('Y-m-d\TH:i:s\Z')]);
        $row = $stmt->fetch(PDO::FETCH_ASSOC);
        if (!is_array($row)) {
            return null;
        }

        return new User((int) $row['id'], (string) $row['name'], (string) $row['email'], (string) $row['password_hash']);
    }

    public function delete(string $token): void
    {
        $stmt = $this->db->pdo()->prepare('DELETE FROM sessions WHERE token_hash = :hash');
        $stmt->execute(['hash' => self::hash($token)]);
    }

    private static function hash(string $token): string
    {
        return hash('sha256', $token);
    }
}
