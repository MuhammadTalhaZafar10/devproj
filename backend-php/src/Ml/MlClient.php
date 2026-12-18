<?php

declare(strict_types=1);

namespace App\Ml;

interface MlClient
{
    /**
     * Send a request to the Python ML service.
     *
     * @param non-empty-string $method
     * @param array<string, string> $query
     *
     * @throws MlUnavailableException when the service cannot be reached or times out
     */
    public function request(string $method, string $path, ?string $jsonBody = null, array $query = []): MlResponse;
}
