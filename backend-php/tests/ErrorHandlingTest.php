<?php

declare(strict_types=1);

namespace App\Tests;

use App\AppBuilder;
use App\Config;

final class ErrorHandlingTest extends ApiTestCase
{
    public function testMissingCatalogGivesJson500WithoutTrace(): void
    {
        $app = AppBuilder::build(
            new Config(dbPath: $this->dbFile, catalogPath: '/nonexistent/catalog.json', appEnv: 'test'),
            $this->ml,
        );
        $request = (new \Slim\Psr7\Factory\ServerRequestFactory())->createServerRequest('GET', 'http://localhost/api/buildings');
        $response = $app->handle($request);
        self::assertSame(500, $response->getStatusCode());
        $data = json_decode((string) $response->getBody(), true);
        self::assertIsArray($data);
        self::assertArrayHasKey('error', $data);
        self::assertArrayNotHasKey('trace', $data);
    }

    public function testUnexpectedExceptionHidesDetailsOutsideDev(): void
    {
        // A database path that cannot be created forces a RuntimeException/PDOException.
        $app = AppBuilder::build(
            new Config(dbPath: '/proc/forbidden/app.sqlite', catalogPath: __DIR__ . '/../data/buildings_catalog.json', appEnv: 'test'),
            $this->ml,
        );
        $request = (new \Slim\Psr7\Factory\ServerRequestFactory())->createServerRequest('GET', 'http://localhost/api/auth/me')
            ->withHeader('Authorization', 'Bearer abc');
        $response = $app->handle($request);
        self::assertSame(500, $response->getStatusCode());
        $data = json_decode((string) $response->getBody(), true);
        self::assertSame(['error' => 'Internal server error'], $data);
    }

    public function testDevModeIncludesTrace(): void
    {
        $app = AppBuilder::build(
            new Config(dbPath: '/proc/forbidden/app.sqlite', catalogPath: __DIR__ . '/../data/buildings_catalog.json', appEnv: 'dev'),
            $this->ml,
        );
        $request = (new \Slim\Psr7\Factory\ServerRequestFactory())->createServerRequest('GET', 'http://localhost/api/auth/me')
            ->withHeader('Authorization', 'Bearer abc');
        $previous = ini_set('error_log', '/dev/null');
        $data = json_decode((string) $app->handle($request)->getBody(), true);
        if ($previous !== false) {
            ini_set('error_log', $previous);
        }
        self::assertIsArray($data);
        self::assertArrayHasKey('trace', $data);
    }
}
