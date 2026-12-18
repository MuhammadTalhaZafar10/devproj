import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, catchError, map, of, shareReplay, tap } from 'rxjs';

/** Same-origin default: nginx (Docker) and the dev-server proxy both forward /api to PHP. */
export const DEFAULT_API_BASE = '/api';

/**
 * Where the backend lives. Read once from config.json next to the page so the host can be
 * changed after deployment without rebuilding. Without a value, the relative path /api is used.
 */
@Injectable({ providedIn: 'root' })
export class ApiConfigService {
  private readonly http = inject(HttpClient);
  private resolved = DEFAULT_API_BASE;

  readonly base$: Observable<string> = this.http.get<{ apiBase?: string }>('config.json').pipe(
    map((c) => (c.apiBase || DEFAULT_API_BASE).replace(/\/+$/, '')),
    catchError(() => of(DEFAULT_API_BASE)),
    tap((b) => (this.resolved = b)),
    shareReplay(1),
  );

  /** True for URLs that point at the backend, so the bearer token is never sent elsewhere. */
  isApiUrl(url: string): boolean {
    return url.startsWith(`${this.resolved}/`) || url.startsWith(`${DEFAULT_API_BASE}/`);
  }
}
