<?php

declare(strict_types=1);

namespace App\Tests;

use App\Ml\MlClient;
use App\Ml\MlResponse;
use App\Ml\MlUnavailableException;

/**
 * Scriptable stand-in for the Python service.
 */
final class FakeMlClient implements MlClient
{
    public bool $down = false;

    /** @var array<string, MlResponse> responses keyed by "METHOD /path" */
    public array $responses = [];

    /** @var list<array{method: string, path: string, body: ?string, query: array<string, string>}> */
    public array $calls = [];

    public function __construct()
    {
        $this->responses['GET /health'] = MlResponse::json(200, ['status' => 'ok', 'inference_mode' => 'model']);
        $this->responses['POST /predict'] = MlResponse::json(200, [
            'prediction' => 'Medium',
            'probabilities' => ['Low' => 0.1, 'Medium' => 0.7, 'High' => 0.2],
            'explanation' => [['feature' => 'mean_kwh', 'impact' => 0.31]],
            'task' => 'classification',
        ]);
        $this->responses['GET /model-info'] = MlResponse::json(200, ['model' => 'LightGBM', 'feature_count' => 40]);
        $this->responses['GET /results'] = MlResponse::json(200, ['accuracy' => 0.8]);
        $this->responses['GET /novelty'] = MlResponse::json(404, ['error' => 'cls_novelty_results.json has not been generated yet.']);
        $this->responses['GET /examples'] = MlResponse::json(200, [['id' => 1]]);
    }

    public function request(string $method, string $path, ?string $jsonBody = null, array $query = []): MlResponse
    {
        $this->calls[] = ['method' => $method, 'path' => $path, 'body' => $jsonBody, 'query' => $query];
        if ($this->down) {
            throw new MlUnavailableException();
        }

        return $this->responses[strtoupper($method) . ' ' . $path] ?? MlResponse::json(404, ['error' => 'not found']);
    }

    /**
     * @return array{method: string, path: string, body: ?string, query: array<string, string>}|null
     */
    public function lastCall(): ?array
    {
        return $this->calls === [] ? null : $this->calls[array_key_last($this->calls)];
    }
}
