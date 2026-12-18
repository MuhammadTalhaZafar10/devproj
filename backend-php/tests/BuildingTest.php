<?php

declare(strict_types=1);

namespace App\Tests;

final class BuildingTest extends ApiTestCase
{
    public function testListReturnsBuildingsWithoutSampleWeek(): void
    {
        $response = $this->call('GET', '/api/buildings');
        self::assertSame(200, $response->getStatusCode());
        $data = self::json($response);
        self::assertSame(3, $data['total']);
        self::assertSame(1, $data['page']);
        self::assertSame(20, $data['per_page']);
        self::assertSame(['Demo', 'Sample'], $data['sites']);
        self::assertSame(['Education', 'Lodging/residential', 'Office'], $data['uses']);
        self::assertIsArray($data['items']);
        self::assertCount(3, $data['items']);
        foreach ($data['items'] as $item) {
            self::assertIsArray($item);
            self::assertArrayNotHasKey('sample_week', $item);
            self::assertSame(
                ['building_id', 'eui_kwh_m2_yr', 'performance_class', 'primary_use', 'site_id', 'sqm'],
                self::sortedKeys($item),
            );
        }
    }

    public function testFilters(): void
    {
        $bySite = self::json($this->call('GET', '/api/buildings?site=Sample'));
        self::assertSame(1, $bySite['total']);

        $byUse = self::json($this->call('GET', '/api/buildings?use=office'));
        self::assertSame(1, $byUse['total']);

        $byClass = self::json($this->call('GET', '/api/buildings?class=High'));
        self::assertSame(1, $byClass['total']);
        self::assertIsArray($byClass['items']);
        self::assertIsArray($byClass['items'][0]);
        self::assertSame('Demo_lodging_beta', $byClass['items'][0]['building_id']);

        $byQuery = self::json($this->call('GET', '/api/buildings?q=gamma'));
        self::assertSame(1, $byQuery['total']);

        $none = self::json($this->call('GET', '/api/buildings?site=Demo&class=Low'));
        self::assertSame(0, $none['total']);
        self::assertSame([], $none['items']);
        // Dropdown lists describe the whole catalog, not the filtered view.
        self::assertSame(['Demo', 'Sample'], $none['sites']);
    }

    public function testPagination(): void
    {
        $page1 = self::json($this->call('GET', '/api/buildings?per_page=2&page=1'));
        self::assertSame(3, $page1['total']);
        self::assertSame(2, $page1['per_page']);
        self::assertIsArray($page1['items']);
        self::assertCount(2, $page1['items']);

        $page2 = self::json($this->call('GET', '/api/buildings?per_page=2&page=2'));
        self::assertIsArray($page2['items']);
        self::assertCount(1, $page2['items']);

        $beyond = self::json($this->call('GET', '/api/buildings?per_page=2&page=9'));
        self::assertSame([], $beyond['items']);
    }

    public function testPerPageIsClampedAndBadValuesFallBack(): void
    {
        self::assertSame(100, self::json($this->call('GET', '/api/buildings?per_page=5000'))['per_page']);
        self::assertSame(1, self::json($this->call('GET', '/api/buildings?per_page=0'))['per_page']);
        $fallback = self::json($this->call('GET', '/api/buildings?per_page=abc&page=-4'));
        self::assertSame(20, $fallback['per_page']);
        self::assertSame(1, $fallback['page']);
    }

    public function testDetailIncludesSampleWeek(): void
    {
        $response = $this->call('GET', '/api/buildings/Demo_office_alpha');
        self::assertSame(200, $response->getStatusCode());
        $data = self::json($response);
        self::assertSame('Demo_office_alpha', $data['building_id']);
        self::assertIsArray($data['sample_week']);
        self::assertSame('2017-03-06', $data['sample_week']['week_start']);
        self::assertIsArray($data['sample_week']['hourly_kwh']);
        self::assertCount(168, $data['sample_week']['hourly_kwh']);
    }

    public function testDetailUnknownIs404(): void
    {
        $response = $this->call('GET', '/api/buildings/does-not-exist');
        self::assertSame(404, $response->getStatusCode());
        self::assertArrayHasKey('error', self::json($response));
    }

    /**
     * @param array<mixed> $item
     *
     * @return list<string>
     */
    private static function sortedKeys(array $item): array
    {
        $keys = array_map('strval', array_keys($item));
        sort($keys);

        return $keys;
    }
}
