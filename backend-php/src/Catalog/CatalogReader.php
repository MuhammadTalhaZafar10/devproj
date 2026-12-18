<?php

declare(strict_types=1);

namespace App\Catalog;

use App\Http\ApiException;

/**
 * Reads the building catalog JSON file once, on first use.
 *
 * @phpstan-type Building array<string, mixed>
 */
final class CatalogReader
{
    /** @var array<string, array<string, mixed>>|null */
    private ?array $buildings = null;

    public function __construct(private readonly string $path)
    {
    }

    /**
     * Full record (including sample_week) or null when the id is unknown.
     *
     * @return array<string, mixed>|null
     */
    public function find(string $buildingId): ?array
    {
        return $this->load()[$buildingId] ?? null;
    }

    /**
     * Building summary, without sample_week.
     *
     * @param array<string, mixed> $record
     *
     * @return array<string, mixed>
     */
    public static function summary(array $record): array
    {
        unset($record['sample_week']);

        return $record;
    }

    /**
     * Filtered, paginated list of building summaries.
     *
     * @param array{site?: string, use?: string, class?: string, q?: string} $filters
     *
     * @return array{items: list<array<string, mixed>>, total: int, page: int, per_page: int, sites: list<string>, uses: list<string>}
     */
    public function search(array $filters, int $page, int $perPage): array
    {
        $all = $this->load();

        $sites = [];
        $uses = [];
        foreach ($all as $record) {
            $sites[(string) ($record['site_id'] ?? '')] = true;
            $uses[(string) ($record['primary_use'] ?? '')] = true;
        }
        unset($sites[''], $uses['']);
        $siteList = array_map('strval', array_keys($sites));
        $useList = array_map('strval', array_keys($uses));
        sort($siteList, SORT_NATURAL | SORT_FLAG_CASE);
        sort($useList, SORT_NATURAL | SORT_FLAG_CASE);

        $matches = [];
        foreach ($all as $record) {
            if (self::matches($record, $filters)) {
                $matches[] = self::summary($record);
            }
        }

        return [
            'items' => array_slice($matches, ($page - 1) * $perPage, $perPage),
            'total' => count($matches),
            'page' => $page,
            'per_page' => $perPage,
            'sites' => $siteList,
            'uses' => $useList,
        ];
    }

    /**
     * @param array<string, mixed> $record
     * @param array{site?: string, use?: string, class?: string, q?: string} $filters
     */
    private static function matches(array $record, array $filters): bool
    {
        if (isset($filters['site']) && strcasecmp((string) ($record['site_id'] ?? ''), $filters['site']) !== 0) {
            return false;
        }
        if (isset($filters['use']) && strcasecmp((string) ($record['primary_use'] ?? ''), $filters['use']) !== 0) {
            return false;
        }
        if (isset($filters['class']) && strcasecmp((string) ($record['performance_class'] ?? ''), $filters['class']) !== 0) {
            return false;
        }
        if (isset($filters['q'])) {
            $haystack = strtolower(
                (string) ($record['building_id'] ?? '') . ' '
                . (string) ($record['site_id'] ?? '') . ' '
                . (string) ($record['primary_use'] ?? '')
            );
            if (!str_contains($haystack, strtolower($filters['q']))) {
                return false;
            }
        }

        return true;
    }

    /**
     * @return array<string, array<string, mixed>>
     */
    private function load(): array
    {
        if ($this->buildings !== null) {
            return $this->buildings;
        }

        $raw = is_file($this->path) ? file_get_contents($this->path) : false;
        if ($raw === false) {
            throw new ApiException(500, 'Building catalog is not available.');
        }
        $data = json_decode($raw, true);
        if (!is_array($data)) {
            throw new ApiException(500, 'Building catalog is not valid JSON.');
        }

        $buildings = [];
        foreach ($data as $record) {
            if (is_array($record) && isset($record['building_id']) && is_string($record['building_id'])) {
                /** @var array<string, mixed> $record */
                $buildings[$record['building_id']] = $record;
            }
        }
        $this->buildings = $buildings;

        return $buildings;
    }
}
