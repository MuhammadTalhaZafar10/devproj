import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { AuthService, TOKEN_KEY, USER_KEY } from './auth.service';
import { flushConfig, testUser } from './testing';

describe('AuthService', () => {
  let http: HttpTestingController;

  const create = (): AuthService => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
    return TestBed.inject(AuthService);
  };

  beforeEach(() => localStorage.clear());
  afterEach(() => localStorage.clear());

  it('starts anonymous', () => {
    const auth = create();
    expect(auth.isLoggedIn()).toBeFalse();
    expect(auth.user()).toBeNull();
  });

  it('registers, then keeps token and user in localStorage', () => {
    const auth = create();
    auth.register('Ada Lovelace', 'ada@example.com', 'longenough').subscribe();
    flushConfig(http);
    const req = http.expectOne('/api/auth/register');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ name: 'Ada Lovelace', email: 'ada@example.com', password: 'longenough' });
    req.flush({ user: testUser, token: 'tok123' }, { status: 201, statusText: 'Created' });
    expect(auth.isLoggedIn()).toBeTrue();
    expect(auth.user()?.name).toBe('Ada Lovelace');
    expect(localStorage.getItem(TOKEN_KEY)).toBe('tok123');
    expect(JSON.parse(localStorage.getItem(USER_KEY)!).email).toBe('ada@example.com');
  });

  it('logs in against /api/auth/login and exposes the user as a signal', () => {
    const auth = create();
    auth.login('ada@example.com', 'longenough').subscribe();
    flushConfig(http);
    const req = http.expectOne('/api/auth/login');
    expect(req.request.body).toEqual({ email: 'ada@example.com', password: 'longenough' });
    req.flush({ user: testUser, token: 'abc' });
    expect(auth.token()).toBe('abc');
    expect(auth.user()).toEqual(testUser);
  });

  it('does not store a session when login fails', () => {
    const auth = create();
    let status = 0;
    auth.login('ada@example.com', 'wrong').subscribe({ error: (e) => (status = e.status) });
    flushConfig(http);
    http.expectOne('/api/auth/login').flush({ error: 'Invalid credentials' }, { status: 401, statusText: 'Unauthorized' });
    expect(status).toBe(401);
    expect(auth.isLoggedIn()).toBeFalse();
    expect(localStorage.getItem(TOKEN_KEY)).toBeNull();
  });

  it('restores a stored session on start', () => {
    localStorage.setItem(TOKEN_KEY, 'saved');
    localStorage.setItem(USER_KEY, JSON.stringify(testUser));
    const auth = create();
    expect(auth.isLoggedIn()).toBeTrue();
    expect(auth.user()?.id).toBe(1);
  });

  it('logs out through the API and clears the stored session', () => {
    const auth = create();
    auth.setSession({ user: testUser, token: 'tok' });
    let done = false;
    auth.logout().subscribe(() => (done = true));
    flushConfig(http);
    const req = http.expectOne('/api/auth/logout');
    expect(req.request.method).toBe('POST');
    req.flush(null, { status: 204, statusText: 'No Content' });
    expect(done).toBeTrue();
    expect(auth.isLoggedIn()).toBeFalse();
    expect(localStorage.getItem(TOKEN_KEY)).toBeNull();
    expect(localStorage.getItem(USER_KEY)).toBeNull();
  });

  it('still ends the local session when logout cannot reach the server', () => {
    const auth = create();
    auth.setSession({ user: testUser, token: 'tok' });
    auth.logout().subscribe();
    flushConfig(http);
    http.expectOne('/api/auth/logout').error(new ProgressEvent('error'), { status: 0 });
    expect(auth.isLoggedIn()).toBeFalse();
  });

  it('me() refreshes the stored user', () => {
    const auth = create();
    auth.setSession({ user: testUser, token: 'tok' });
    auth.me().subscribe();
    flushConfig(http);
    http.expectOne('/api/auth/me').flush({ user: { ...testUser, name: 'Ada B.' } });
    expect(auth.user()?.name).toBe('Ada B.');
    expect(JSON.parse(localStorage.getItem(USER_KEY)!).name).toBe('Ada B.');
  });

  it('uses apiBase from config.json when it is set', () => {
    const auth = create();
    auth.login('a@b.co', 'longenough').subscribe();
    flushConfig(http, 'https://api.example.org/api/');
    http.expectOne('https://api.example.org/api/auth/login').flush({ user: testUser, token: 't' });
    expect(auth.isLoggedIn()).toBeTrue();
  });
});
