<?php

declare(strict_types=1);

namespace App\Middleware;

use App\Http\ApiException;
use App\Repository\SessionRepository;
use Psr\Http\Message\ResponseInterface;
use Psr\Http\Message\ServerRequestInterface;
use Psr\Http\Server\MiddlewareInterface;
use Psr\Http\Server\RequestHandlerInterface;

/**
 * Requires "Authorization: Bearer <token>" and exposes the user as request
 * attribute "user" and the plain token as attribute "token".
 */
final class AuthMiddleware implements MiddlewareInterface
{
    public function __construct(private readonly SessionRepository $sessions)
    {
    }

    public function process(ServerRequestInterface $request, RequestHandlerInterface $handler): ResponseInterface
    {
        if (preg_match('/^Bearer\s+(\S+)$/i', trim($request->getHeaderLine('Authorization')), $m) !== 1) {
            throw new ApiException(401, 'Authentication required.');
        }
        $token = $m[1];
        $user = $this->sessions->findUser($token);
        if ($user === null) {
            throw new ApiException(401, 'Invalid or expired token.');
        }

        return $handler->handle($request->withAttribute('user', $user)->withAttribute('token', $token));
    }
}
