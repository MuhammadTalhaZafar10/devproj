import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, throwError } from 'rxjs';
import { ApiConfigService } from './api-config.service';
import { AuthService } from './auth.service';

/** Adds the bearer token to backend calls and ends the session when the server rejects it. */
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const auth = inject(AuthService);
  const config = inject(ApiConfigService);
  const token = auth.token();
  const withToken = !!token && config.isApiUrl(req.url);
  const outgoing = withToken ? req.clone({ setHeaders: { Authorization: `Bearer ${token}` } }) : req;
  return next(outgoing).pipe(
    catchError((err: unknown) => {
      if (withToken && err instanceof HttpErrorResponse && err.status === 401) {
        auth.clearSession();
      }
      return throwError(() => err);
    }),
  );
};
