import { TestBed, ComponentFixture } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { BuildingDetailComponent } from './building-detail.component';
import { AuthService } from './auth.service';
import { flushConfig, testDetail, testPrediction, testUser } from './testing';

describe('BuildingDetailComponent', () => {
  let http: HttpTestingController;
  let fixture: ComponentFixture<BuildingDetailComponent>;
  const el = (id: string) => (fixture.nativeElement as HTMLElement).querySelector(`[data-testid="${id}"]`) as HTMLElement | null;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      imports: [BuildingDetailComponent],
      providers: [
        provideRouter([]), provideHttpClient(), provideHttpClientTesting(),
        { provide: ActivatedRoute, useValue: { snapshot: { paramMap: convertToParamMap({ id: 'Panther_office_Lee' }) } } },
      ],
    });
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(BuildingDetailComponent);
    fixture.detectChanges();
    flushConfig(http);
    http.expectOne('/api/buildings/Panther_office_Lee').flush(testDetail('Panther_office_Lee'));
    fixture.detectChanges();
  });
  afterEach(() => localStorage.clear());

  it('shows the building title, facts and a chart of the 168-hour week', () => {
    expect(el('building-title')?.textContent).toContain('Panther_office_Lee');
    expect(fixture.nativeElement.textContent).toContain('Education');
    const d = el('week-chart-line')?.getAttribute('d') ?? '';
    expect(d.split('L').length).toBe(168);
  });

  it('asks an anonymous visitor to log in and sends nothing', () => {
    el('classify-button')!.click();
    fixture.detectChanges();
    expect(el('login-required')).toBeTruthy();
    http.expectNone('/api/predictions');
  });

  it('posts {building_id} to /api/predictions when logged in and shows the result', () => {
    TestBed.inject(AuthService).setSession({ user: testUser, token: 'tok' });
    el('classify-button')!.click();
    const req = http.expectOne('/api/predictions');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ building_id: 'Panther_office_Lee' });
    req.flush(testPrediction(5), { status: 201, statusText: 'Created' });
    fixture.detectChanges();
    expect(el('prediction-class')?.textContent).toContain('Medium');
    expect(el('prediction-probabilities')?.textContent).toContain('70%');
    expect(el('prediction-actual')?.textContent).toContain('Correct');
  });

  it('reports a failed classification without leaving the page', () => {
    TestBed.inject(AuthService).setSession({ user: testUser, token: 'tok' });
    el('classify-button')!.click();
    http.expectOne('/api/predictions').flush({ error: 'ML service unavailable' }, { status: 502, statusText: 'Bad Gateway' });
    fixture.detectChanges();
    expect(el('classify-error')?.textContent).toContain('ML service unavailable');
    expect(el('prediction-class')).toBeNull();
  });
});
