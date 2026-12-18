import { TestBed, ComponentFixture } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { HistoryComponent } from './history.component';
import { flushConfig, testPrediction } from './testing';

describe('HistoryComponent', () => {
  let http: HttpTestingController;
  let fixture: ComponentFixture<HistoryComponent>;
  const rows = () => fixture.nativeElement.querySelectorAll('[data-testid="history-row"]') as NodeListOf<HTMLElement>;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      imports: [HistoryComponent],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(HistoryComponent);
    fixture.detectChanges();
    flushConfig(http);
  });

  it('shows saved predictions in the order the API returned them (newest first)', () => {
    http.expectOne('/api/predictions').flush({
      items: [
        testPrediction(2, { building_id: 'Fox_lodging_B', predicted_class: 'High', correct: false, actual_class: 'Low', created_at: '2026-12-18T11:00:00Z' }),
        testPrediction(1, { building_id: 'Panther_office_A' }),
      ],
    });
    fixture.detectChanges();
    expect(rows().length).toBe(2);
    expect(rows()[0].textContent).toContain('Fox_lodging_B');
    expect(rows()[0].textContent).toContain('Not correct');
    expect(rows()[1].textContent).toContain('Panther_office_A');
    expect(rows()[1].textContent).toContain('Correct');
  });

  it('links each row back to its building', () => {
    http.expectOne('/api/predictions').flush({ items: [testPrediction(1, { building_id: 'Panther_office_A' })] });
    fixture.detectChanges();
    const link = rows()[0].querySelector('a') as HTMLAnchorElement;
    expect(link.getAttribute('href')).toContain('/catalog/Panther_office_A');
  });

  it('says so when nothing is saved yet', () => {
    http.expectOne('/api/predictions').flush({ items: [] });
    fixture.detectChanges();
    expect(rows().length).toBe(0);
    expect(fixture.nativeElement.querySelector('[data-testid="history-empty"]')).toBeTruthy();
  });

  it('shows the API error message, for example when the session has expired', () => {
    http.expectOne('/api/predictions').flush({ error: 'Unauthorized' }, { status: 401, statusText: 'Unauthorized' });
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Unauthorized');
  });

  it('shows "backend not reachable" when no backend answers', () => {
    http.expectOne('/api/predictions').error(new ProgressEvent('error'), { status: 0 });
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('[data-testid="backend-unreachable"]')).toBeTruthy();
  });
});
