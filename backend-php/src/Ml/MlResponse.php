<?php

declare(strict_types=1);

namespace App\Ml;

final class MlResponse
{
    public function __construct(
        public readonly int $status,
        public readonly string $body,
    ) {
    }

    public static function json(int $status, mixed $data): self
    {
        return new self($status, (string) json_encode($data));
    }

    /**
     * Decoded body, or null when the body is not valid JSON.
     */
    public function decoded(): mixed
    {
        return json_decode($this->body, true);
    }

    /**
     * Error message in an ML error body, or a fallback.
     */
    public function errorMessage(string $fallback): string
    {
        $data = $this->decoded();
        if (is_array($data) && isset($data['error']) && is_string($data['error']) && $data['error'] !== '') {
            return $data['error'];
        }

        return $fallback;
    }
}
