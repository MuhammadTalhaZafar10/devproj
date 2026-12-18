<?php

declare(strict_types=1);

namespace App\Tests;

final class HealthAndCorsTest extends ApiTestCase
{
    public function testHealthReportsMlStatus(): void
    {
        $response = $this->call('GET', '/api/health');
        self::assertSame(200, $response->getStatusCode());
        self::assertSame(
            ['status' => 'ok', 'service' => 'backend-php', 'version' => '1.0.0', 'ml' => ['reachable' => true, 'model_loaded' => true]],
            self::json($response),
        );
    }

    public function testHealthStaysOkWhenMlIsDown(): void
    {
        $this->ml->down = true;
        $response = $this->call('GET', '/api/health');
        self::assertSame(200, $response->getStatusCode());
        $data = self::json($response);
        self::assertSame(['reachable' => false, 'model_loaded' => false], $data['ml']);
    }

    public function testUnknownRouteIsJson404(): void
    {
        $response = $this->call('GET', '/api/nope');
        self::assertSame(404, $response->getStatusCode());
        self::assertSame('application/json', $response->getHeaderLine('Content-Type'));
        self::assertArrayHasKey('error', self::json($response));
    }

    public function testWrongMethodIsJson405(): void
    {
        $response = $this->call('DELETE', '/api/health');
        self::assertSame(405, $response->getStatusCode());
        self::assertArrayHasKey('error', self::json($response));
    }

    public function testCorsPreflightFromAllowedOrigin(): void
    {
        $response = $this->call('OPTIONS', '/api/predictions', null, [
            'Origin' => 'http://localhost:4200',
            'Access-Control-Request-Method' => 'POST',
            'Access-Control-Request-Headers' => 'authorization,content-type',
        ]);
        self::assertSame(204, $response->getStatusCode());
        self::assertSame('http://localhost:4200', $response->getHeaderLine('Access-Control-Allow-Origin'));
        self::assertSame('GET, POST, OPTIONS', $response->getHeaderLine('Access-Control-Allow-Methods'));
        self::assertSame('Content-Type, Authorization', $response->getHeaderLine('Access-Control-Allow-Headers'));
        self::assertSame('', (string) $response->getBody());
    }

    public function testCorsHeadersOnNormalAndErrorResponses(): void
    {
        $ok = $this->call('GET', '/api/health', null, ['Origin' => 'http://localhost:4200']);
        self::assertSame('http://localhost:4200', $ok->getHeaderLine('Access-Control-Allow-Origin'));

        $notFound = $this->call('GET', '/api/nope', null, ['Origin' => 'http://localhost:4200']);
        self::assertSame('http://localhost:4200', $notFound->getHeaderLine('Access-Control-Allow-Origin'));
    }

    public function testCorsIgnoresUnlistedOrigin(): void
    {
        $response = $this->call('OPTIONS', '/api/predictions', null, ['Origin' => 'https://evil.example']);
        self::assertSame(204, $response->getStatusCode());
        self::assertFalse($response->hasHeader('Access-Control-Allow-Origin'));
    }
}
