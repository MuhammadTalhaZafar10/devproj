<?php

declare(strict_types=1);

namespace App\Controller;

use App\Catalog\CatalogReader;
use App\Http\ApiException;
use App\Http\Json;
use App\Ml\MlClient;
use App\Repository\PredictionRepository;
use DateTimeImmutable;
use Psr\Http\Message\ResponseInterface;
use Psr\Http\Message\ServerRequestInterface;

final class PredictionController extends BaseController
{
    private const CLASSES = ['Low', 'Medium', 'High'];
    private const HOURS = 168;

    public function __construct(
        private readonly PredictionRepository $predictions,
        private readonly CatalogReader $catalog,
        private readonly MlClient $ml,
    ) {
    }

    public function create(ServerRequestInterface $request, ResponseInterface $response): ResponseInterface
    {
        $user = self::user($request);
        $body = Json::body($request);

        $buildingId = $body['building_id'] ?? null;
        if ($buildingId !== null && (!is_string($buildingId) || trim($buildingId) === '')) {
            throw new ApiException(422, 'building_id must be a non-empty string.');
        }
        $building = $buildingId === null ? null : $this->catalog->find($buildingId);

        $weekStart = $body['week_start'] ?? null;
        if ($weekStart !== null && !self::isDate($weekStart)) {
            throw new ApiException(422, 'week_start must be a date in YYYY-MM-DD format.');
        }

        $hourly = $body['hourly_kwh'] ?? null;
        if ($hourly === null) {
            if ($buildingId === null) {
                throw new ApiException(422, 'Provide building_id or hourly_kwh.');
            }
            if ($building === null) {
                throw new ApiException(404, 'Building not found.');
            }
            $sample = $building['sample_week'] ?? null;
            if (!is_array($sample) || !isset($sample['hourly_kwh']) || !is_array($sample['hourly_kwh'])) {
                throw new ApiException(422, 'This building has no sample week; provide hourly_kwh.');
            }
            $hourly = $sample['hourly_kwh'];
            if ($weekStart === null && isset($sample['week_start']) && is_string($sample['week_start'])) {
                $weekStart = $sample['week_start'];
            }
        }
        $hourly = self::validateHourly($hourly);

        $mlRequest = ['hourly_kwh' => $hourly];
        if ($weekStart !== null) {
            $mlRequest['week_start'] = $weekStart;
        }
        $ml = $this->ml->request('POST', '/predict', (string) json_encode($mlRequest, JSON_PRESERVE_ZERO_FRACTION));

        if ($ml->status >= 500) {
            throw new ApiException(502, 'ML service unavailable');
        }
        if ($ml->status >= 400) {
            throw new ApiException(422, $ml->errorMessage('The ML service rejected the request.'));
        }
        [$class, $probabilities, $explanation] = self::parseMlResult($ml->decoded());

        $actual = null;
        $correct = null;
        if ($building !== null && isset($building['performance_class']) && is_string($building['performance_class'])) {
            $actual = $building['performance_class'];
            $correct = $actual === $class;
        }

        $prediction = $this->predictions->create(
            $user->id,
            $buildingId === null ? null : trim($buildingId),
            $class,
            $probabilities,
            $actual,
            $correct,
            $explanation,
        );

        return Json::respond($response, $prediction, 201);
    }

    public function list(ServerRequestInterface $request, ResponseInterface $response): ResponseInterface
    {
        return Json::respond($response, ['items' => $this->predictions->listForUser(self::user($request)->id)]);
    }

    /**
     * @param array<string, string> $args
     */
    public function detail(ServerRequestInterface $request, ResponseInterface $response, array $args): ResponseInterface
    {
        $id = $args['id'] ?? '';
        $prediction = ctype_digit($id) && strlen($id) < 18
            ? $this->predictions->findForUser((int) $id, self::user($request)->id)
            : null;
        if ($prediction === null) {
            throw new ApiException(404, 'Prediction not found.');
        }

        return Json::respond($response, $prediction);
    }

    private static function isDate(mixed $value): bool
    {
        if (!is_string($value)) {
            return false;
        }
        $date = DateTimeImmutable::createFromFormat('!Y-m-d', $value);

        return $date !== false && $date->format('Y-m-d') === $value;
    }

    /**
     * @return list<int|float|null>
     */
    private static function validateHourly(mixed $value): array
    {
        if (!is_array($value) || !array_is_list($value) || count($value) !== self::HOURS) {
            throw new ApiException(422, 'hourly_kwh must be an array of exactly ' . self::HOURS . ' numbers or nulls.');
        }
        $clean = [];
        foreach ($value as $item) {
            if ($item !== null && !is_int($item) && !is_float($item)) {
                throw new ApiException(422, 'hourly_kwh must contain only numbers or nulls.');
            }
            $clean[] = $item;
        }

        return $clean;
    }

    /**
     * @return array{0: string, 1: array<string, float>, 2: list<mixed>}
     */
    private static function parseMlResult(mixed $data): array
    {
        if (!is_array($data) || !isset($data['prediction']) || !in_array($data['prediction'], self::CLASSES, true)) {
            throw new ApiException(502, 'Unexpected response from the ML service.');
        }
        $probs = [];
        $raw = $data['probabilities'] ?? null;
        foreach (self::CLASSES as $class) {
            if (!is_array($raw) || !isset($raw[$class]) || !is_numeric($raw[$class])) {
                throw new ApiException(502, 'Unexpected response from the ML service.');
            }
            $probs[$class] = (float) $raw[$class];
        }
        $explanation = isset($data['explanation']) && is_array($data['explanation']) ? array_values($data['explanation']) : [];

        return [(string) $data['prediction'], $probs, $explanation];
    }
}
