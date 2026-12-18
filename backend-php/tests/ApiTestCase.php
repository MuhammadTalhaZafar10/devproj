<?php

declare(strict_types=1);

namespace App\Tests;

use App\AppBuilder;
use App\Config;
use PHPUnit\Framework\TestCase;
use Psr\Container\ContainerInterface;
use Psr\Http\Message\ResponseInterface;
use Slim\App;
use Slim\Psr7\Factory\ServerRequestFactory;
use Slim\Psr7\Factory\StreamFactory;

abstract class ApiTestCase extends TestCase
{
    protected FakeMlClient $ml;

    /** @var App<ContainerInterface|null> */
    protected App $app;

    protected string $dbFile;

    protected function setUp(): void
    {
        $this->dbFile = sys_get_temp_dir() . '/bdg2-php-test-' . bin2hex(random_bytes(6)) . '.sqlite';
        $this->ml = new FakeMlClient();
        $this->app = AppBuilder::build(
            new Config(
                mlServiceUrl: 'http://ml.invalid',
                dbPath: $this->dbFile,
                catalogPath: __DIR__ . '/../data/buildings_catalog.json',
                corsOrigins: ['http://localhost:4200'],
                appEnv: 'test',
            ),
            $this->ml,
        );
    }

    protected function tearDown(): void
    {
        foreach ([$this->dbFile, $this->dbFile . '-journal'] as $file) {
            if (is_file($file)) {
                unlink($file);
            }
        }
    }

    /**
     * @param array<mixed>|string|null $body array is JSON-encoded, string is sent raw
     * @param array<string, string> $headers
     */
    protected function call(string $method, string $uri, array|string|null $body = null, array $headers = [], ?string $token = null): ResponseInterface
    {
        $request = (new ServerRequestFactory())->createServerRequest($method, 'http://localhost' . $uri);
        if ($token !== null) {
            $request = $request->withHeader('Authorization', 'Bearer ' . $token);
        }
        foreach ($headers as $name => $value) {
            $request = $request->withHeader($name, $value);
        }
        if ($body !== null) {
            $raw = is_string($body) ? $body : (string) json_encode($body);
            $request = $request
                ->withHeader('Content-Type', 'application/json')
                ->withBody((new StreamFactory())->createStream($raw));
        }

        return $this->app->handle($request);
    }

    /**
     * @return array<string, mixed>
     */
    protected static function json(ResponseInterface $response): array
    {
        $data = json_decode((string) $response->getBody(), true);
        self::assertIsArray($data);

        /** @var array<string, mixed> $data */
        return $data;
    }

    /**
     * Register a user and return the bearer token.
     */
    protected function registerUser(string $email = 'ada@example.com', string $name = 'Ada Lovelace'): string
    {
        $response = $this->call('POST', '/api/auth/register', ['name' => $name, 'email' => $email, 'password' => 'correct-horse']);
        self::assertSame(201, $response->getStatusCode());
        $token = self::json($response)['token'];
        self::assertIsString($token);

        return $token;
    }

    /**
     * @return list<float>
     */
    protected static function week(float $value = 12.5): array
    {
        return array_fill(0, 168, $value);
    }
}
