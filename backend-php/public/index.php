<?php

declare(strict_types=1);

use App\AppBuilder;
use App\Config;

require __DIR__ . '/../vendor/autoload.php';

AppBuilder::build(Config::fromEnv())->run();
