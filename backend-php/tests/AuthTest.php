<?php

declare(strict_types=1);

namespace App\Tests;

use PDO;

final class AuthTest extends ApiTestCase
{
    public function testRegisterSucceeds(): void
    {
        $response = $this->call('POST', '/api/auth/register', ['name' => 'Ada Lovelace', 'email' => 'Ada@Example.com', 'password' => 'correct-horse']);
        self::assertSame(201, $response->getStatusCode());
        $data = self::json($response);
        self::assertIsArray($data['user']);
        self::assertSame('Ada Lovelace', $data['user']['name']);
        self::assertSame('ada@example.com', $data['user']['email']);
        self::assertIsInt($data['user']['id']);
        self::assertArrayNotHasKey('password_hash', $data['user']);
        self::assertIsString($data['token']);
        self::assertSame(64, strlen($data['token']));
    }

    public function testDuplicateEmailIs409(): void
    {
        $this->registerUser('dup@example.com');
        $response = $this->call('POST', '/api/auth/register', ['name' => 'Other', 'email' => 'DUP@example.com', 'password' => 'another-pass']);
        self::assertSame(409, $response->getStatusCode());
        self::assertArrayHasKey('error', self::json($response));
    }

    /**
     * @return array<string, array{array<string, mixed>}>
     */
    public static function badRegistrations(): array
    {
        return [
            'short password' => [['name' => 'A', 'email' => 'a@example.com', 'password' => 'short']],
            'bad email' => [['name' => 'A', 'email' => 'not-an-email', 'password' => 'long-enough']],
            'empty name' => [['name' => '  ', 'email' => 'a@example.com', 'password' => 'long-enough']],
            'missing fields' => [[]],
            'wrong types' => [['name' => 5, 'email' => ['x'], 'password' => 12345678]],
        ];
    }

    /**
     * @param array<string, mixed> $payload
     */
    #[\PHPUnit\Framework\Attributes\DataProvider('badRegistrations')]
    public function testBadRegistrationInputIs422(array $payload): void
    {
        $response = $this->call('POST', '/api/auth/register', $payload);
        self::assertSame(422, $response->getStatusCode());
        self::assertArrayHasKey('error', self::json($response));
    }

    public function testMalformedJsonIs400(): void
    {
        $response = $this->call('POST', '/api/auth/register', '{not json');
        self::assertSame(400, $response->getStatusCode());
        self::assertArrayHasKey('error', self::json($response));
    }

    public function testLoginSucceeds(): void
    {
        $this->registerUser('login@example.com');
        $response = $this->call('POST', '/api/auth/login', ['email' => 'login@example.com', 'password' => 'correct-horse']);
        self::assertSame(200, $response->getStatusCode());
        $data = self::json($response);
        self::assertIsString($data['token']);
        self::assertIsArray($data['user']);
        self::assertSame('login@example.com', $data['user']['email']);
    }

    public function testLoginWithWrongPasswordIs401(): void
    {
        $this->registerUser('wrong@example.com');
        $response = $this->call('POST', '/api/auth/login', ['email' => 'wrong@example.com', 'password' => 'not-the-password']);
        self::assertSame(401, $response->getStatusCode());
    }

    public function testLoginWithUnknownEmailIs401(): void
    {
        $response = $this->call('POST', '/api/auth/login', ['email' => 'ghost@example.com', 'password' => 'whatever-123']);
        self::assertSame(401, $response->getStatusCode());
    }

    public function testMeWithToken(): void
    {
        $token = $this->registerUser('me@example.com', 'Me Myself');
        $response = $this->call('GET', '/api/auth/me', null, [], $token);
        self::assertSame(200, $response->getStatusCode());
        $data = self::json($response);
        self::assertIsArray($data['user']);
        self::assertSame('me@example.com', $data['user']['email']);
    }

    public function testMeWithoutTokenIs401(): void
    {
        self::assertSame(401, $this->call('GET', '/api/auth/me')->getStatusCode());
        self::assertSame(401, $this->call('GET', '/api/auth/me', null, [], str_repeat('a', 64))->getStatusCode());
    }

    public function testLogoutInvalidatesTheToken(): void
    {
        $token = $this->registerUser('out@example.com');
        self::assertSame(204, $this->call('POST', '/api/auth/logout', null, [], $token)->getStatusCode());
        self::assertSame(401, $this->call('GET', '/api/auth/me', null, [], $token)->getStatusCode());
    }

    public function testSecretsAreNotStoredInPlainText(): void
    {
        $token = $this->registerUser('hash@example.com');
        $pdo = new PDO('sqlite:' . $this->dbFile);
        $hash = self::scalar($pdo, 'SELECT password_hash FROM users');
        self::assertIsString($hash);
        self::assertTrue(password_verify('correct-horse', $hash));
        $stored = self::scalar($pdo, 'SELECT token_hash FROM sessions');
        self::assertSame(hash('sha256', $token), $stored);
        self::assertNotSame($token, $stored);
    }

    private static function scalar(PDO $pdo, string $sql): mixed
    {
        $statement = $pdo->query($sql);
        self::assertNotFalse($statement);

        return $statement->fetchColumn();
    }
}
