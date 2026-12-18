<?php

declare(strict_types=1);

namespace App\Controller;

use App\Http\ApiException;
use App\Http\Json;
use App\Ml\MlClient;
use Psr\Http\Message\ResponseInterface;
use Psr\Http\Message\ServerRequestInterface;

/**
 * Pass-through routes: the ML response (and its status code) is returned unchanged.
 * An unreachable ML service gives 502 {"error": "ML service unavailable"}.
 */
final class MlProxyController
{
    public function __construct(private readonly MlClient $ml)
    {
    }

    public function get(string $mlPath): \Closure
    {
        return function (ServerRequestInterface $request, ResponseInterface $response) use ($mlPath): ResponseInterface {
            $query = [];
            foreach ($request->getQueryParams() as $key => $value) {
                if (is_string($value)) {
                    $query[(string) $key] = $value;
                }
            }
            $ml = $this->ml->request('GET', $mlPath, null, $query);

            return Json::raw($response, $ml->body, $ml->status);
        };
    }

    public function predict(ServerRequestInterface $request, ResponseInterface $response): ResponseInterface
    {
        $raw = (string) $request->getBody();
        if (json_decode($raw) === null && trim($raw) !== 'null') {
            throw new ApiException(400, 'Invalid JSON payload.');
        }
        $ml = $this->ml->request('POST', '/predict', $raw);

        return Json::raw($response, $ml->body, $ml->status);
    }
}
