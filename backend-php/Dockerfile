# syntax=docker/dockerfile:1
FROM php:8.3-apache

LABEL org.opencontainers.image.title="bdg2-backend-php" \
      org.opencontainers.image.description="PHP REST API for the BDG2 building energy classification capstone" \
      org.opencontainers.image.version="1.0.0" \
      version="1.0.0"

# unzip lets Composer unpack dist archives; libsqlite3-dev is only needed if pdo_sqlite must be built.
RUN apt-get update \
    && apt-get install -y --no-install-recommends unzip libsqlite3-dev \
    && rm -rf /var/lib/apt/lists/* \
    && (php -m | grep -qi '^pdo_sqlite$' || docker-php-ext-install pdo_sqlite) \
    && a2enmod rewrite headers

# Serve /var/www/public and let public/.htaccess take effect.
RUN sed -ri -e 's!/var/www/html!/var/www/public!g' /etc/apache2/sites-available/*.conf \
    && printf '%s\n' \
        'ServerName localhost' \
        '<Directory /var/www/public>' \
        '    AllowOverride All' \
        '    Require all granted' \
        '</Directory>' > /etc/apache2/conf-available/app.conf \
    && a2enconf app

COPY --from=composer:2 /usr/bin/composer /usr/bin/composer
ENV COMPOSER_ALLOW_SUPERUSER=1 COMPOSER_NO_INTERACTION=1

WORKDIR /var/www

# Dependencies first so this layer is cached until composer.json/composer.lock change.
COPY composer.json composer.lock ./
RUN composer install --no-dev --no-scripts --no-autoloader --prefer-dist

COPY public ./public
COPY src ./src
COPY data ./data
RUN composer install --no-dev --optimize-autoloader --no-scripts \
    && mkdir -p /var/www/storage \
    && chown -R www-data:www-data /var/www/storage \
    && chmod 775 /var/www/storage

ENV APP_ENV=prod \
    ML_SERVICE_URL=http://ml-service:5000 \
    DB_PATH=/var/www/storage/app.sqlite \
    CATALOG_PATH=/var/www/data/buildings_catalog.json \
    CORS_ORIGINS=http://localhost,http://localhost:4200

VOLUME ["/var/www/storage"]
EXPOSE 80

# PHP itself makes the request, so no curl/wget is needed. It exits 1 on a connection error or HTTP >= 400.
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD ["php", "-r", "exit(@file_get_contents('http://127.0.0.1/api/health') === false ? 1 : 0);"]
