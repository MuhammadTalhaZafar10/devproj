<?php

declare(strict_types=1);

namespace App\Controller;

use App\Config;
use App\Http\Json;
use App\Ml\MlClient;
use App\Ml\MlUnavailableException;
use Psr\Http\Message\ResponseInterface;
use Psr\Http\Message\ServerRequestInterface;

final class HealthController
{
    public function __construct(private readonly MlClient $ml)
    {
    }

    public function __invoke(ServerRequestInterface $request, ResponseInterface $response): ResponseInterface
    {
        $reachable = false;
        $modelLoaded = false;
        try {
            $ml = $this->ml->request('GET', '/health');
            $reachable = true;
            $data = $ml->decoded();
            $modelLoaded = $ml->status === 200 && is_array($data) && ($data['inference_mode'] ?? null) === 'model';
        } catch (MlUnavailableException) {
            // Reported through ml.reachable; the PHP service itself is healthy.
        }

        return Json::respond($response, [
            'status' => 'ok',
            'service' => 'backend-php',
            'version' => Config::VERSION,
            'ml' => ['reachable' => $reachable, 'model_loaded' => $modelLoaded],
        ]);
    }
}
