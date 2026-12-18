import { TestBed } from '@angular/core/testing';
import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { authInterceptor } from './auth.interceptor';
import { AuthService } from './auth.service';
import { testUser } from './testing';

describe('authInterceptor', () => {
  let http: HttpClient;
  let ctrl: HttpTestingController;
  let auth: AuthService;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(withInterceptors([authInterceptor])), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpClient);
    ctrl = TestBed.inject(HttpTestingController);
    auth = TestBed.inject(AuthService);
  });
  afterEach(() => localStorage.clear());

  it('adds the bearer token to API calls', () => {
    auth.setSession({ user: testUser, token: 'secret' });
    http.get('/api/predictions').subscribe();
    expect(ctrl.expectOne('/api/predictions').request.headers.get('Authorization')).toBe('Bearer secret');
  });

  it('sends no header when nobody is logged in', () => {
    http.get('/api/buildings').subscribe();
    expect(ctrl.expectOne('/api/buildings').request.headers.has('Authorization')).toBeFalse();
  });

  it('never sends the token to static files or other hosts', () => {
    auth.setSession({ user: testUser, token: 'secret' });
    http.get('classification_results.json').subscribe();
    http.get('https://elsewhere.example/data').subscribe();
    expect(ctrl.expectOne('classification_results.json').request.headers.has('Authorization')).toBeFalse();
    expect(ctrl.expectOne('https://elsewhere.example/data').request.headers.has('Authorization')).toBeFalse();
  });

  it('clears the session when the API answers 401', () => {
    auth.setSession({ user: testUser, token: 'expired' });
    let status = 0;
    http.get('/api/auth/me').subscribe({ error: (e) => (status = e.status) });
    ctrl.expectOne('/api/auth/me').flush({ error: 'Unauthorized' }, { status: 401, statusText: 'Unauthorized' });
    expect(status).toBe(401);
    expect(auth.isLoggedIn()).toBeFalse();
    expect(localStorage.getItem('bdg2.token')).toBeNull();
  });

  it('keeps the session on other errors', () => {
    auth.setSession({ user: testUser, token: 'ok' });
    http.get('/api/buildings/x').subscribe({ error: () => undefined });
    ctrl.expectOne('/api/buildings/x').flush({ error: 'Not found' }, { status: 404, statusText: 'Not Found' });
    expect(auth.isLoggedIn()).toBeTrue();
  });
});
