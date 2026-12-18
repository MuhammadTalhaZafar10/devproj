import { Injectable, computed, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, catchError, finalize, map, of, switchMap, tap } from 'rxjs';
import { ApiConfigService } from './api-config.service';
import { AuthResponse, User } from './models';

export const TOKEN_KEY = 'bdg2.token';
export const USER_KEY = 'bdg2.user';

function readUser(): User | null {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as User) : null;
  } catch {
    return null;
  }
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly config = inject(ApiConfigService);

  private readonly tokenSignal = signal<string | null>(localStorage.getItem(TOKEN_KEY));
  private readonly userSignal = signal<User | null>(readUser());

  readonly user = this.userSignal.asReadonly();
  readonly token = this.tokenSignal.asReadonly();
  readonly isLoggedIn = computed(() => !!this.tokenSignal() && !!this.userSignal());

  register(name: string, email: string, password: string): Observable<AuthResponse> {
    return this.config.base$.pipe(
      switchMap((b) => this.http.post<AuthResponse>(`${b}/auth/register`, { name, email, password })),
      tap((r) => this.setSession(r)),
    );
  }

  login(email: string, password: string): Observable<AuthResponse> {
    return this.config.base$.pipe(
      switchMap((b) => this.http.post<AuthResponse>(`${b}/auth/login`, { email, password })),
      tap((r) => this.setSession(r)),
    );
  }

  /** The session ends locally even if the server cannot be reached. */
  logout(): Observable<void> {
    if (!this.tokenSignal()) {
      this.clearSession();
      return of(undefined);
    }
    return this.config.base$.pipe(
      switchMap((b) => this.http.post<void>(`${b}/auth/logout`, {})),
      catchError(() => of(undefined)),
      map(() => undefined),
      finalize(() => this.clearSession()),
    );
  }

  /** Asks the server who the stored token belongs to and refreshes the stored user. */
  me(): Observable<User> {
    return this.config.base$.pipe(
      switchMap((b) => this.http.get<{ user: User }>(`${b}/auth/me`)),
      map((r) => r.user),
      tap((u) => {
        this.userSignal.set(u);
        localStorage.setItem(USER_KEY, JSON.stringify(u));
      }),
    );
  }

  setSession(r: AuthResponse): void {
    localStorage.setItem(TOKEN_KEY, r.token);
    localStorage.setItem(USER_KEY, JSON.stringify(r.user));
    this.tokenSignal.set(r.token);
    this.userSignal.set(r.user);
  }

  clearSession(): void {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    this.tokenSignal.set(null);
    this.userSignal.set(null);
  }
}
