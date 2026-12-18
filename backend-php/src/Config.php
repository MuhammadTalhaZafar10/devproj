<?php

declare(strict_types=1);

namespace App;

/**
 * Runtime configuration, normally read from environment variables.
 */
final class Config
{
    public const VERSION = '1.0.0';

    /**
     * @param list<string> $corsOrigins
     */
    public function __construct(
        public readonly string $mlServiceUrl = 'http://ml-service:5000',
        public readonly string $dbPath = '/var/www/storage/app.sqlite',
        public readonly string $catalogPath = '/var/www/data/buildings_catalog.json',
        public readonly array $corsOrigins = [],
        public readonly string $appEnv = 'prod',
    ) {
    }

    public static function fromEnv(): self
    {
        $defaults = new self();

        return new self(
            mlServiceUrl: self::env('ML_SERVICE_URL', $defaults->mlServiceUrl),
            dbPath: self::resolve(self::env('DB_PATH', $defaults->dbPath)),
            catalogPath: self::resolve(self::env('CATALOG_PATH', $defaults->catalogPath)),
            corsOrigins: self::splitList(self::env('CORS_ORIGINS', 'http://localhost,http://localhost:4200')),
            appEnv: self::env('APP_ENV', $defaults->appEnv),
        );
    }

    public function isDev(): bool
    {
        return $this->appEnv === 'dev';
    }

    /**
     * @return list<string>
     */
    public static function splitList(string $value): array
    {
        $items = [];
        foreach (explode(',', $value) as $part) {
            $part = trim($part);
            if ($part !== '') {
                $items[] = $part;
            }
        }

        return $items;
    }

    /**
     * Relative paths are resolved against the project folder, not the web server's working directory.
     */
    private static function resolve(string $path): string
    {
        return str_starts_with($path, '/') ? $path : dirname(__DIR__) . '/' . $path;
    }

    private static function env(string $name, string $default): string
    {
        $value = getenv($name);
        if ($value === false || $value === '') {
            $fromServer = $_SERVER[$name] ?? null;
            $value = is_string($fromServer) ? $fromServer : false;
        }

        return ($value === false || $value === '') ? $default : $value;
    }
}
