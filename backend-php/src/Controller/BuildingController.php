<?php

declare(strict_types=1);

namespace App\Controller;

use App\Catalog\CatalogReader;
use App\Http\ApiException;
use App\Http\Json;
use Psr\Http\Message\ResponseInterface;
use Psr\Http\Message\ServerRequestInterface;

final class BuildingController
{
    public function __construct(private readonly CatalogReader $catalog)
    {
    }

    public function list(ServerRequestInterface $request, ResponseInterface $response): ResponseInterface
    {
        $params = $request->getQueryParams();

        $filters = [];
        foreach (['site', 'use', 'class', 'q'] as $key) {
            $value = $params[$key] ?? null;
            if (is_string($value) && trim($value) !== '') {
                $filters[$key] = trim($value);
            }
        }

        $page = max(1, self::intParam($params['page'] ?? null, 1));
        $perPage = min(100, max(1, self::intParam($params['per_page'] ?? null, 20)));

        return Json::respond($response, $this->catalog->search($filters, $page, $perPage));
    }

    /**
     * @param array<string, string> $args
     */
    public function detail(ServerRequestInterface $request, ResponseInterface $response, array $args): ResponseInterface
    {
        $record = $this->catalog->find($args['id'] ?? '');
        if ($record === null) {
            throw new ApiException(404, 'Building not found.');
        }

        return Json::respond($response, $record);
    }

    private static function intParam(mixed $value, int $default): int
    {
        if (is_string($value) && preg_match('/^-?\d{1,9}$/', $value) === 1) {
            return (int) $value;
        }

        return $default;
    }
}
