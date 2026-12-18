<?php

declare(strict_types=1);

namespace App;

final class User
{
    public function __construct(
        public readonly int $id,
        public readonly string $name,
        public readonly string $email,
        public readonly string $passwordHash,
    ) {
    }

    /**
     * @return array{id: int, name: string, email: string}
     */
    public function toPublic(): array
    {
        return ['id' => $this->id, 'name' => $this->name, 'email' => $this->email];
    }
}
