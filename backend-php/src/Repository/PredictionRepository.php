<?php

declare(strict_types=1);

namespace App\Repository;

use App\Database;
use PDO;

final class PredictionRepository
{
    public function __construct(private readonly Database $db)
    {
    }

    /**
     * @param array<string, float> $probabilities
     * @param list<mixed> $explanation
     *
     * @return array<string, mixed> the Prediction JSON shape
     */
    public function create(
        int $userId,
        ?string $buildingId,
        string $predictedClass,
        array $probabilities,
        ?string $actualClass,
        ?bool $correct,
        array $explanation,
    ): array {
        $pdo = $this->db->pdo();
        $createdAt = gmdate('Y-m-d\TH:i:s\Z');
        $stmt = $pdo->prepare(
            'INSERT INTO predictions
                (user_id, building_id, predicted_class, probabilities, actual_class, correct, explanation, created_at)
             VALUES (:user, :building, :class, :probs, :actual, :correct, :explanation, :created)'
        );
        $stmt->bindValue('user', $userId, PDO::PARAM_INT);
        $stmt->bindValue('building', $buildingId, $buildingId === null ? PDO::PARAM_NULL : PDO::PARAM_STR);
        $stmt->bindValue('class', $predictedClass);
        $stmt->bindValue('probs', (string) json_encode($probabilities, JSON_PRESERVE_ZERO_FRACTION));
        $stmt->bindValue('actual', $actualClass, $actualClass === null ? PDO::PARAM_NULL : PDO::PARAM_STR);
        $stmt->bindValue('correct', $correct === null ? null : (int) $correct, $correct === null ? PDO::PARAM_NULL : PDO::PARAM_INT);
        $stmt->bindValue('explanation', (string) json_encode($explanation));
        $stmt->bindValue('created', $createdAt);
        $stmt->execute();

        return [
            'id' => (int) $pdo->lastInsertId(),
            'building_id' => $buildingId,
            'predicted_class' => $predictedClass,
            'probabilities' => $probabilities,
            'actual_class' => $actualClass,
            'correct' => $correct,
            'explanation' => $explanation,
            'created_at' => $createdAt,
        ];
    }

    /**
     * Newest first, the user's own rows only.
     *
     * @return list<array<string, mixed>>
     */
    public function listForUser(int $userId): array
    {
        $stmt = $this->db->pdo()->prepare('SELECT * FROM predictions WHERE user_id = :user ORDER BY id DESC');
        $stmt->execute(['user' => $userId]);

        $items = [];
        foreach ($stmt->fetchAll(PDO::FETCH_ASSOC) as $row) {
            if (is_array($row)) {
                $items[] = self::toShape($row);
            }
        }

        return $items;
    }

    /**
     * @return array<string, mixed>|null
     */
    public function findForUser(int $id, int $userId): ?array
    {
        $stmt = $this->db->pdo()->prepare('SELECT * FROM predictions WHERE id = :id AND user_id = :user');
        $stmt->execute(['id' => $id, 'user' => $userId]);
        $row = $stmt->fetch(PDO::FETCH_ASSOC);

        return is_array($row) ? self::toShape($row) : null;
    }

    /**
     * @param array<mixed> $row
     *
     * @return array<string, mixed>
     */
    private static function toShape(array $row): array
    {
        return [
            'id' => (int) $row['id'],
            'building_id' => $row['building_id'] === null ? null : (string) $row['building_id'],
            'predicted_class' => (string) $row['predicted_class'],
            'probabilities' => json_decode((string) $row['probabilities'], true),
            'actual_class' => $row['actual_class'] === null ? null : (string) $row['actual_class'],
            'correct' => $row['correct'] === null ? null : (bool) $row['correct'],
            'explanation' => json_decode((string) $row['explanation'], true),
            'created_at' => (string) $row['created_at'],
        ];
    }
}
