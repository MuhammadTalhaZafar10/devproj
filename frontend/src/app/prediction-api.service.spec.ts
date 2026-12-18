import { TestBed } from '@angular/core/testing';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { PredictionApiService } from './prediction-api.service';
import { AuthService } from './auth.service';
import { authInterceptor } from './auth.interceptor';
import { flushConfig, testPrediction, testUser } from './testing';

describe('PredictionApiService', () => {
  let http: HttpTestingController;
  let api: PredictionApiService;
  const week = Array.from({ length: 168 }, () => 5);

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(withInterceptors([authInterceptor])), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
    api = TestBed.inject(PredictionApiService);
  });
  afterEach(() => localStorage.clear());

  it('defaults the API base to /api when config.json cannot be read', () => {
    let status = '';
    api.health().subscribe((h) => (status = h.status));
    http.expectOne('config.json').flush('missing', { status: 404, statusText: 'Not Found' });
    http.expectOne('/api/health').flush({ status: 'ok', service: 'backend-php', version: '1.0.0', ml: { reachable: true, model_loaded: true } });
    expect(status).toBe('ok');
  });

  it('uses /api when config.json has no apiBase', () => {
    let status = '';
    api.health().subscribe((h) => (status = h.status));
    http.expectOne('config.json').flush({});
    http.expectOne('/api/health').flush({ status: 'ok' });
    expect(status).toBe('ok');
  });

  it('anonymous users predict through POST /api/predict, which is not stored', () => {
    let cls = '';
    api.predict({ hourly_kwh: week, week_start: '2017-03-06' }).subscribe((p) => (cls = p.prediction));
    flushConfig(http);
    const req = http.expectOne('/api/predict');
    expect(req.request.headers.has('Authorization')).toBeFalse();
    req.flush({ prediction: 'High', probabilities: { Low: 0, Medium: 0.1, High: 0.9 }, model: 'lightgbm' });
    expect(cls).toBe('High');
  });

  it('logged-in users also save the prediction via POST /api/predictions with hourly_kwh', () => {
    TestBed.inject(AuthService).setSession({ user: testUser, token: 'tok' });
    let cls = '';
    api.predict({ hourly_kwh: week, air_temperature: [1], week_start: '2017-03-06' }).subscribe((p) => (cls = p.prediction));
    flushConfig(http);
    const req = http.expectOne('/api/predictions');
    expect(req.request.body).toEqual({ hourly_kwh: week, week_start: '2017-03-06' });
    expect(req.request.headers.get('Authorization')).toBe('Bearer tok');
    req.flush(testPrediction(9, { building_id: null, predicted_class: 'Low' }), { status: 201, statusText: 'Created' });
    expect(cls).toBe('Low');
  });

  it('falls back to /api/predict when the stored session turns out to be expired', () => {
    TestBed.inject(AuthService).setSession({ user: testUser, token: 'old' });
    let cls = '';
    api.predict({ hourly_kwh: week }).subscribe((p) => (cls = p.prediction));
    flushConfig(http);
    http.expectOne('/api/predictions').flush({ error: 'Unauthorized' }, { status: 401, statusText: 'Unauthorized' });
    http.expectOne('/api/predict').flush({ prediction: 'Medium', probabilities: { Low: 0.2, Medium: 0.6, High: 0.2 }, model: 'lightgbm' });
    expect(cls).toBe('Medium');
    expect(TestBed.inject(AuthService).isLoggedIn()).toBeFalse();
  });
});
