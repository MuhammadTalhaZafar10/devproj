<?php

declare(strict_types=1);

namespace App\Tests;

final class ProxyTest extends ApiTestCase
{
    public function testPredictIsPassedThroughAndNotStored(): void
    {
        $token = $this->registerUser();
        $body = ['hourly_kwh' => self::week()];
        $response = $this->call('POST', '/api/predict', $body);
        self::assertSame(200, $response->getStatusCode());
        $data = self::json($response);
        self::assertSame('Medium', $data['prediction']);
        self::assertSame('classification', $data['task']);

        $sent = $this->ml->lastCall();
        self::assertNotNull($sent);
        self::assertSame('POST', $sent['method']);
        self::assertSame(json_encode($body), $sent['body']);

        $history = self::json($this->call('GET', '/api/predictions', null, [], $token));
        self::assertSame([], $history['items']);
    }

    public function testPredictInvalidJsonIs400WithoutCallingMl(): void
    {
        $response = $this->call('POST', '/api/predict', '{broken');
        self::assertSame(400, $response->getStatusCode());
        self::assertSame([], $this->ml->calls);
    }

    public function testMlErrorStatusIsPassedThrough(): void
    {
        $this->ml->responses['POST /predict'] = \App\Ml\MlResponse::json(400, ['error' => 'Provide hourly_kwh']);
        $response = $this->call('POST', '/api/predict', ['x' => 1]);
        self::assertSame(400, $response->getStatusCode());
        self::assertSame(['error' => 'Provide hourly_kwh'], self::json($response));
    }

    /**
     * @return array<string, array{string, int}>
     */
    public static function getRoutes(): array
    {
        return [
            'model-info' => ['/api/model-info', 200],
            'results' => ['/api/results', 200],
            'novelty (ml 404 passed through)' => ['/api/novelty', 404],
            'examples' => ['/api/examples', 200],
        ];
    }

    #[\PHPUnit\Framework\Attributes\DataProvider('getRoutes')]
    public function testGetRoutesPassThroughStatus(string $path, int $status): void
    {
        $response = $this->call('GET', $path);
        self::assertSame($status, $response->getStatusCode());
        self::assertSame('application/json', $response->getHeaderLine('Content-Type'));
    }

    public function testExamplesForwardsQueryString(): void
    {
        $this->call('GET', '/api/examples?n=3');
        $sent = $this->ml->lastCall();
        self::assertNotNull($sent);
        self::assertSame(['n' => '3'], $sent['query']);
    }

    public function testPassThroughWhenMlDownIs502(): void
    {
        $this->ml->down = true;
        foreach (['/api/model-info', '/api/results', '/api/novelty', '/api/examples'] as $path) {
            $response = $this->call('GET', $path);
            self::assertSame(502, $response->getStatusCode(), $path);
            self::assertSame(['error' => 'ML service unavailable'], self::json($response));
        }
        $post = $this->call('POST', '/api/predict', ['hourly_kwh' => self::week()]);
        self::assertSame(502, $post->getStatusCode());
    }
}
