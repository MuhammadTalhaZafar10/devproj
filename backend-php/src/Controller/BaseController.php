<?php

declare(strict_types=1);

namespace App\Controller;

use App\Http\ApiException;
use App\User;
use Psr\Http\Message\ServerRequestInterface;

abstract class BaseController
{
    protected static function user(ServerRequestInterface $request): User
    {
        $user = $request->getAttribute('user');
        if (!$user instanceof User) {
            throw new ApiException(401, 'Authentication required.');
        }

        return $user;
    }
}
