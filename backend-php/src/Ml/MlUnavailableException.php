<?php

declare(strict_types=1);

namespace App\Ml;

use App\Http\ApiException;

final class MlUnavailableException extends ApiException
{
    public function __construct(string $message = 'ML service unavailable')
    {
        parent::__construct(502, $message);
    }
}
