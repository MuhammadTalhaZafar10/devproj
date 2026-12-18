<?php

declare(strict_types=1);

namespace App\Http;

use Psr\Http\Message\ResponseFactoryInterface;
use Psr\Http\Message\ResponseInterface;
use Psr\Http\Message\ServerRequestInterface;
use Slim\Exception\HttpException;
use Slim\Exception\HttpMethodNotAllowedException;
use Slim\Exception\HttpNotFoundException;
use Throwable;

/**
 * Turns every exception into a JSON {"error": ...} response.
 * Stack traces are only included when APP_ENV=dev.
 */
final class JsonErrorHandler
{
    public function __construct(
        private readonly ResponseFactoryInterface $responses,
        private readonly bool $dev,
        private readonly bool $log = true,
    ) {
    }

    public function __invoke(ServerRequestInterface $request, Throwable $e): ResponseInterface
    {
        $headers = [];
        if ($e instanceof ApiException) {
            $status = $e->status();
            $message = $e->getMessage();
        } elseif ($e instanceof HttpMethodNotAllowedException) {
            $status = 405;
            $message = 'Method not allowed';
            $headers['Allow'] = implode(', ', $e->getAllowedMethods());
        } elseif ($e instanceof HttpNotFoundException) {
            $status = 404;
            $message = 'Not found';
        } elseif ($e instanceof HttpException) {
            $status = $e->getCode() >= 400 && $e->getCode() < 600 ? $e->getCode() : 500;
            $message = $e->getMessage();
        } else {
            $status = 500;
            $message = 'Internal server error';
            if ($this->log) {
                error_log(sprintf('Unhandled %s: %s in %s:%d', $e::class, $e->getMessage(), $e->getFile(), $e->getLine()));
            }
        }

        $payload = ['error' => $message];
        if ($this->dev && $status >= 500) {
            $payload['detail'] = $e->getMessage();
            $payload['trace'] = explode("\n", $e->getTraceAsString());
        }

        $response = Json::respond($this->responses->createResponse(), $payload, $status);
        foreach ($headers as $name => $value) {
            $response = $response->withHeader($name, $value);
        }

        return $response;
    }
}
