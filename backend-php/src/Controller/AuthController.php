<?php

declare(strict_types=1);

namespace App\Controller;

use App\Http\ApiException;
use App\Http\Json;
use App\Repository\SessionRepository;
use App\Repository\UserRepository;
use PDOException;
use Psr\Http\Message\ResponseInterface;
use Psr\Http\Message\ServerRequestInterface;

final class AuthController extends BaseController
{
    /** Hash of a throw-away password, verified against when the email is unknown (evens out timing). */
    private const DUMMY_HASH = '$2y$10$t7j97q4PFqCMS3vXQUfs3e4LeJqqZyokD786NtMmaEAjgC2uVC6Ym';

    public function __construct(
        private readonly UserRepository $users,
        private readonly SessionRepository $sessions,
    ) {
    }

    public function register(ServerRequestInterface $request, ResponseInterface $response): ResponseInterface
    {
        $body = Json::body($request);
        $name = is_string($body['name'] ?? null) ? trim($body['name']) : '';
        $email = is_string($body['email'] ?? null) ? strtolower(trim($body['email'])) : '';
        $password = is_string($body['password'] ?? null) ? $body['password'] : '';

        $problems = [];
        if ($name === '' || mb_strlen($name) > 100) {
            $problems[] = 'name is required (max 100 characters)';
        }
        if ($email === '' || strlen($email) > 254 || filter_var($email, FILTER_VALIDATE_EMAIL) === false) {
            $problems[] = 'email must be a valid email address';
        }
        if (mb_strlen($password) < 8 || mb_strlen($password) > 128) {
            $problems[] = 'password must be 8 to 128 characters';
        }
        if ($problems !== []) {
            throw new ApiException(422, 'Invalid input: ' . implode('; ', $problems) . '.');
        }

        try {
            $user = $this->users->create($name, $email, password_hash($password, PASSWORD_DEFAULT));
        } catch (PDOException $e) {
            // The unique index on users.email rejects a duplicate.
            if ($this->emailTaken($email)) {
                throw new ApiException(409, 'An account with this email already exists.');
            }
            throw $e;
        }

        return Json::respond($response, [
            'user' => $user->toPublic(),
            'token' => $this->sessions->create($user->id),
        ], 201);
    }

    public function login(ServerRequestInterface $request, ResponseInterface $response): ResponseInterface
    {
        $body = Json::body($request);
        $email = is_string($body['email'] ?? null) ? strtolower(trim($body['email'])) : '';
        $password = is_string($body['password'] ?? null) ? $body['password'] : '';

        $user = $email === '' ? null : $this->users->findByEmail($email);
        $valid = password_verify($password, $user->passwordHash ?? self::DUMMY_HASH);
        if ($user === null || !$valid) {
            throw new ApiException(401, 'Invalid email or password.');
        }

        return Json::respond($response, [
            'user' => $user->toPublic(),
            'token' => $this->sessions->create($user->id),
        ]);
    }

    public function me(ServerRequestInterface $request, ResponseInterface $response): ResponseInterface
    {
        return Json::respond($response, ['user' => self::user($request)->toPublic()]);
    }

    public function logout(ServerRequestInterface $request, ResponseInterface $response): ResponseInterface
    {
        $token = $request->getAttribute('token');
        if (is_string($token)) {
            $this->sessions->delete($token);
        }

        return $response->withStatus(204);
    }

    private function emailTaken(string $email): bool
    {
        return $this->users->findByEmail($email) !== null;
    }
}
