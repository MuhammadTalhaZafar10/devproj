<?php

declare(strict_types=1);

namespace App\Ml;

/**
 * Talks to the Flask service over HTTP using the curl extension.
 */
final class HttpMlClient implements MlClient
{
    private readonly string $baseUrl;

    public function __construct(string $baseUrl, private readonly int $timeoutSeconds = 10)
    {
        $this->baseUrl = rtrim($baseUrl, '/');
    }

    /**
     * @param non-empty-string $method
     * @param array<string, string> $query
     */
    public function request(string $method, string $path, ?string $jsonBody = null, array $query = []): MlResponse
    {
        $url = $this->baseUrl . '/' . ltrim($path, '/');
        if ($query !== []) {
            $url .= '?' . http_build_query($query);
        }

        $curl = curl_init($url);
        if ($curl === false) {
            throw new MlUnavailableException();
        }

        $headers = ['Accept: application/json'];
        curl_setopt($curl, CURLOPT_CUSTOMREQUEST, strtoupper($method));
        curl_setopt($curl, CURLOPT_RETURNTRANSFER, true);
        curl_setopt($curl, CURLOPT_TIMEOUT, $this->timeoutSeconds);
        curl_setopt($curl, CURLOPT_CONNECTTIMEOUT, min(5, $this->timeoutSeconds));
        curl_setopt($curl, CURLOPT_FOLLOWLOCATION, false);
        if ($jsonBody !== null && $jsonBody !== '') {
            $headers[] = 'Content-Type: application/json';
            curl_setopt($curl, CURLOPT_POSTFIELDS, $jsonBody);
        }
        curl_setopt($curl, CURLOPT_HTTPHEADER, $headers);

        $body = curl_exec($curl);
        $status = (int) curl_getinfo($curl, CURLINFO_RESPONSE_CODE);
        curl_close($curl);

        if (!is_string($body) || $status === 0) {
            throw new MlUnavailableException();
        }

        return new MlResponse($status, $body);
    }
}
