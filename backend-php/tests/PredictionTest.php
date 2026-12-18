<?php

declare(strict_types=1);

namespace App\Tests;

use App\Ml\MlResponse;

final class PredictionTest extends ApiTestCase
{
    public function testCreateFromBuildingIdUsesSampleWeekAndCatalogTruth(): void
    {
        $token = $this->registerUser();
        $response = $this->call('POST', '/api/predictions', ['building_id' => 'Demo_office_alpha'], [], $token);
        self::assertSame(201, $response->getStatusCode());
        $data = self::json($response);
        self::assertIsInt($data['id']);
        self::assertSame('Demo_office_alpha', $data['building_id']);
        self::assertSame('Medium', $data['predicted_class']);
        self::assertSame(['Low' => 0.1, 'Medium' => 0.7, 'High' => 0.2], $data['probabilities']);
        self::assertSame('Medium', $data['actual_class']);
        self::assertTrue($data['correct']);
        self::assertIsArray($data['explanation']);
        self::assertMatchesRegularExpression('/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/', (string) $data['created_at']);

        $sent = $this->ml->lastCall();
        self::assertNotNull($sent);
        self::assertSame('/predict', $sent['path']);
        $payload = json_decode((string) $sent['body'], true);
        self::assertIsArray($payload);
        self::assertCount(168, $payload['hourly_kwh']);
        self::assertSame('2017-03-06', $payload['week_start']);
    }

    public function testCorrectIsFalseWhenClassesDiffer(): void
    {
        $token = $this->registerUser();
        $data = self::json($this->call('POST', '/api/predictions', ['building_id' => 'Sample_education_gamma'], [], $token));
        self::assertSame('Low', $data['actual_class']);
        self::assertFalse($data['correct']);
    }

    public function testCreateFromRawHourlyKwhHasNoTruth(): void
    {
        $token = $this->registerUser();
        $body = ['hourly_kwh' => self::week(), 'week_start' => '2018-01-01'];
        $response = $this->call('POST', '/api/predictions', $body, [], $token);
        self::assertSame(201, $response->getStatusCode());
        $data = self::json($response);
        self::assertNull($data['building_id']);
        self::assertNull($data['actual_class']);
        self::assertNull($data['correct']);

        $sent = $this->ml->lastCall();
        self::assertNotNull($sent);
        $payload = json_decode((string) $sent['body'], true);
        self::assertIsArray($payload);
        self::assertSame('2018-01-01', $payload['week_start']);
    }

    public function testNullReadingsAreAccepted(): void
    {
        $token = $this->registerUser();
        $hours = self::week();
        /** @var list<float|null> $hours */
        $hours[3] = null;
        $response = $this->call('POST', '/api/predictions', ['hourly_kwh' => $hours], [], $token);
        self::assertSame(201, $response->getStatusCode());
    }

    public function testHourlyKwhWithBuildingIdKeepsBuildingTruth(): void
    {
        $token = $this->registerUser();
        $data = self::json($this->call('POST', '/api/predictions', ['building_id' => 'Demo_lodging_beta', 'hourly_kwh' => self::week(300.0)], [], $token));
        self::assertSame('Demo_lodging_beta', $data['building_id']);
        self::assertSame('High', $data['actual_class']);
    }

    public function testCreateWithoutTokenIs401(): void
    {
        $response = $this->call('POST', '/api/predictions', ['building_id' => 'Demo_office_alpha']);
        self::assertSame(401, $response->getStatusCode());
        self::assertSame([], $this->ml->calls);
    }

    /**
     * @return array<string, array{array<string, mixed>, int}>
     */
    public static function invalidBodies(): array
    {
        $short = array_fill(0, 167, 1.0);

        return [
            'empty body object' => [[], 422],
            'wrong length' => [['hourly_kwh' => $short], 422],
            'string reading' => [['hourly_kwh' => array_merge(array_fill(0, 167, 1.0), ['x'])], 422],
            'not a list' => [['hourly_kwh' => 'nope'], 422],
            'bad week_start' => [['hourly_kwh' => array_fill(0, 168, 1.0), 'week_start' => '2018-13-45'], 422],
            'bad building_id type' => [['building_id' => 42], 422],
            'unknown building only' => [['building_id' => 'ghost'], 404],
        ];
    }

    /**
     * @param array<string, mixed> $body
     */
    #[\PHPUnit\Framework\Attributes\DataProvider('invalidBodies')]
    public function testInvalidInputIsRejectedWithoutCallingMl(array $body, int $status): void
    {
        $token = $this->registerUser();
        $response = $this->call('POST', '/api/predictions', $body, [], $token);
        self::assertSame($status, $response->getStatusCode());
        self::assertArrayHasKey('error', self::json($response));
        self::assertSame([], $this->ml->calls);
    }

    public function testMlUnreachableIs502(): void
    {
        $token = $this->registerUser();
        $this->ml->down = true;
        $response = $this->call('POST', '/api/predictions', ['building_id' => 'Demo_office_alpha'], [], $token);
        self::assertSame(502, $response->getStatusCode());
        self::assertSame(['error' => 'ML service unavailable'], self::json($response));
    }

    public function testMlServerErrorIs502(): void
    {
        $token = $this->registerUser();
        $this->ml->responses['POST /predict'] = MlResponse::json(503, ['error' => 'No trained model artifact loaded.']);
        $response = $this->call('POST', '/api/predictions', ['building_id' => 'Demo_office_alpha'], [], $token);
        self::assertSame(502, $response->getStatusCode());
    }

    public function testMlClientErrorIs422WithMlMessage(): void
    {
        $token = $this->registerUser();
        $this->ml->responses['POST /predict'] = MlResponse::json(400, ['error' => 'hourly_kwh must contain 168 values.']);
        $response = $this->call('POST', '/api/predictions', ['hourly_kwh' => self::week()], [], $token);
        self::assertSame(422, $response->getStatusCode());
        self::assertSame(['error' => 'hourly_kwh must contain 168 values.'], self::json($response));
    }

    public function testNothingIsStoredWhenMlFails(): void
    {
        $token = $this->registerUser();
        $this->ml->down = true;
        $this->call('POST', '/api/predictions', ['building_id' => 'Demo_office_alpha'], [], $token);
        $list = self::json($this->call('GET', '/api/predictions', null, [], $token));
        self::assertSame([], $list['items']);
    }

    public function testHistoryShowsOnlyOwnRowsNewestFirst(): void
    {
        $ada = $this->registerUser('ada@example.com');
        $bob = $this->registerUser('bob@example.com', 'Bob');

        $first = self::json($this->call('POST', '/api/predictions', ['building_id' => 'Demo_office_alpha'], [], $ada));
        $second = self::json($this->call('POST', '/api/predictions', ['building_id' => 'Demo_lodging_beta'], [], $ada));
        $this->call('POST', '/api/predictions', ['building_id' => 'Sample_education_gamma'], [], $bob);

        $adaHistory = self::json($this->call('GET', '/api/predictions', null, [], $ada));
        self::assertIsArray($adaHistory['items']);
        self::assertCount(2, $adaHistory['items']);
        self::assertIsArray($adaHistory['items'][0]);
        self::assertSame($second['id'], $adaHistory['items'][0]['id']);
        self::assertIsArray($adaHistory['items'][1]);
        self::assertSame($first['id'], $adaHistory['items'][1]['id']);

        $bobHistory = self::json($this->call('GET', '/api/predictions', null, [], $bob));
        self::assertIsArray($bobHistory['items']);
        self::assertCount(1, $bobHistory['items']);
    }

    public function testHistoryRequiresAuth(): void
    {
        self::assertSame(401, $this->call('GET', '/api/predictions')->getStatusCode());
        self::assertSame(401, $this->call('GET', '/api/predictions/1')->getStatusCode());
    }

    public function testOwnPredictionById(): void
    {
        $token = $this->registerUser();
        $created = self::json($this->call('POST', '/api/predictions', ['building_id' => 'Demo_office_alpha'], [], $token));
        $response = $this->call('GET', '/api/predictions/' . $created['id'], null, [], $token);
        self::assertSame(200, $response->getStatusCode());
        self::assertSame($created, self::json($response));
    }

    public function testAnotherUsersPredictionIs404(): void
    {
        $ada = $this->registerUser('ada@example.com');
        $bob = $this->registerUser('bob@example.com', 'Bob');
        $created = self::json($this->call('POST', '/api/predictions', ['building_id' => 'Demo_office_alpha'], [], $ada));

        self::assertSame(404, $this->call('GET', '/api/predictions/' . $created['id'], null, [], $bob)->getStatusCode());
        self::assertSame(404, $this->call('GET', '/api/predictions/99999', null, [], $ada)->getStatusCode());
        self::assertSame(404, $this->call('GET', '/api/predictions/abc', null, [], $ada)->getStatusCode());
    }
}
