<?php

declare(strict_types=1);

namespace App\Http;

use Psr\Http\Message\ResponseInterface;
use Psr\Http\Message\ServerRequestInterface;

final class Json
{
    public static function respond(ResponseInterface $response, mixed $data, int $status = 200): ResponseInterface
    {
        $response->getBody()->write((string) json_encode($data, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_PRESERVE_ZERO_FRACTION));

        return $response->withStatus($status)->withHeader('Content-Type', 'application/json');
    }

    public static function raw(ResponseInterface $response, string $body, int $status): ResponseInterface
    {
        $response->getBody()->write($body);

        return $response->withStatus($status)->withHeader('Content-Type', 'application/json');
    }

    /**
     * Decode the request body as a JSON object.
     *
     * @return array<string, mixed>
     */
    public static function body(ServerRequestInterface $request): array
    {
        $raw = (string) $request->getBody();
        if (trim($raw) === '') {
            throw new ApiException(400, 'Request body must be a JSON object.');
        }
        $data = json_decode($raw, true);
        if (!is_array($data) || ($data !== [] && array_is_list($data))) {
            throw new ApiException(400, 'Request body must be a JSON object.');
        }

        /** @var array<string, mixed> $data */
        return $data;
    }
}
