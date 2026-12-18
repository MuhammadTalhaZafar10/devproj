<?php

declare(strict_types=1);

namespace App\Http;

use RuntimeException;

/**
 * An error that is safe to show to the client as {"error": message}.
 */
class ApiException extends RuntimeException
{
    public function __construct(private readonly int $status, string $message)
    {
        parent::__construct($message, $status);
    }

    public function status(): int
    {
        return $this->status;
    }
}
