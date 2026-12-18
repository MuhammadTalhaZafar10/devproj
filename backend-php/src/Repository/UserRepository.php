<?php

declare(strict_types=1);

namespace App\Repository;

use App\Database;
use App\User;
use PDO;

final class UserRepository
{
    public function __construct(private readonly Database $db)
    {
    }

    public function create(string $name, string $email, string $passwordHash): User
    {
        $pdo = $this->db->pdo();
        $stmt = $pdo->prepare('INSERT INTO users (name, email, password_hash, created_at) VALUES (:name, :email, :hash, :created)');
        $stmt->execute([
            'name' => $name,
            'email' => $email,
            'hash' => $passwordHash,
            'created' => gmdate('Y-m-d\TH:i:s\Z'),
        ]);

        return new User((int) $pdo->lastInsertId(), $name, $email, $passwordHash);
    }

    public function findByEmail(string $email): ?User
    {
        $stmt = $this->db->pdo()->prepare('SELECT id, name, email, password_hash FROM users WHERE email = :email');
        $stmt->execute(['email' => $email]);

        return self::hydrate($stmt->fetch(PDO::FETCH_ASSOC));
    }

    public function findById(int $id): ?User
    {
        $stmt = $this->db->pdo()->prepare('SELECT id, name, email, password_hash FROM users WHERE id = :id');
        $stmt->execute(['id' => $id]);

        return self::hydrate($stmt->fetch(PDO::FETCH_ASSOC));
    }

    private static function hydrate(mixed $row): ?User
    {
        if (!is_array($row)) {
            return null;
        }

        return new User(
            (int) $row['id'],
            (string) $row['name'],
            (string) $row['email'],
            (string) $row['password_hash'],
        );
    }
}
