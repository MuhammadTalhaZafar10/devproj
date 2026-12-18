<?php

declare(strict_types=1);

namespace App;

use App\Catalog\CatalogReader;
use App\Controller\AuthController;
use App\Controller\BuildingController;
use App\Controller\HealthController;
use App\Controller\MlProxyController;
use App\Controller\PredictionController;
use App\Http\JsonErrorHandler;
use App\Middleware\AuthMiddleware;
use App\Middleware\CorsMiddleware;
use App\Ml\HttpMlClient;
use App\Ml\MlClient;
use App\Repository\PredictionRepository;
use App\Repository\SessionRepository;
use App\Repository\UserRepository;
use Psr\Container\ContainerInterface;
use Slim\App;
use Slim\Factory\AppFactory;
use Slim\Routing\RouteCollectorProxy;

final class AppBuilder
{
    /**
     * Build the Slim application. Pass a fake MlClient in tests.
     *
     * @return App<ContainerInterface|null>
     */
    public static function build(Config $config, ?MlClient $ml = null): App
    {
        $ml ??= new HttpMlClient($config->mlServiceUrl, 10);
        $db = new Database($config->dbPath);
        $catalog = new CatalogReader($config->catalogPath);
        $users = new UserRepository($db);
        $sessions = new SessionRepository($db);
        $predictions = new PredictionRepository($db);

        $health = new HealthController($ml);
        $auth = new AuthController($users, $sessions);
        $buildings = new BuildingController($catalog);
        $predictionsController = new PredictionController($predictions, $catalog, $ml);
        $proxy = new MlProxyController($ml);
        $requireAuth = new AuthMiddleware($sessions);

        $app = AppFactory::create();
        $responses = $app->getResponseFactory();

        $app->group('/api', function (RouteCollectorProxy $api) use ($health, $auth, $buildings, $predictionsController, $proxy, $requireAuth): void {
            $api->get('/health', $health);

            $api->post('/auth/register', [$auth, 'register']);
            $api->post('/auth/login', [$auth, 'login']);
            $api->get('/auth/me', [$auth, 'me'])->add($requireAuth);
            $api->post('/auth/logout', [$auth, 'logout'])->add($requireAuth);

            $api->get('/buildings', [$buildings, 'list']);
            $api->get('/buildings/{id}', [$buildings, 'detail']);

            $api->post('/predictions', [$predictionsController, 'create'])->add($requireAuth);
            $api->get('/predictions', [$predictionsController, 'list'])->add($requireAuth);
            $api->get('/predictions/{id}', [$predictionsController, 'detail'])->add($requireAuth);

            $api->post('/predict', [$proxy, 'predict']);
            $api->get('/model-info', $proxy->get('/model-info'));
            $api->get('/results', $proxy->get('/results'));
            $api->get('/novelty', $proxy->get('/novelty'));
            $api->get('/examples', $proxy->get('/examples'));
        });

        // Added innermost to outermost: routing, error handling, CORS (so errors get CORS headers too).
        $app->addRoutingMiddleware();
        $errors = $app->addErrorMiddleware(false, false, false);
        $errors->setDefaultErrorHandler(new JsonErrorHandler($responses, $config->isDev(), $config->appEnv !== 'test'));
        $app->add(new CorsMiddleware($config->corsOrigins, $responses));

        return $app;
    }
}
