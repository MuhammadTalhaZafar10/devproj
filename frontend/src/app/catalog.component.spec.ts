import { TestBed, ComponentFixture } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { CatalogComponent } from './catalog.component';
import { flushConfig, testBuilding } from './testing';

const page = (n: number, total = n, pageNo = 1) => ({
  items: Array.from({ length: n }, (_, i) => testBuilding(`Panther_office_${i}`)),
  total, page: pageNo, per_page: 20, sites: ['Panther', 'Fox'], uses: ['Education', 'Office'],
});

describe('CatalogComponent', () => {
  let http: HttpTestingController;
  let fixture: ComponentFixture<CatalogComponent>;

  const listCall = () => http.expectOne((r) => r.url === '/api/buildings');
  const text = () => (fixture.nativeElement as HTMLElement).textContent ?? '';
  const q = (sel: string) => fixture.nativeElement.querySelectorAll(sel) as NodeListOf<HTMLElement>;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      imports: [CatalogComponent],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(CatalogComponent);
    fixture.detectChanges();
    flushConfig(http);
  });

  it('lists buildings from GET /api/buildings, one catalog-row each', () => {
    const req = listCall();
    expect(req.request.params.get('page')).toBe('1');
    expect(req.request.params.get('per_page')).toBe('20');
    expect(req.request.params.has('site')).toBeFalse();
    req.flush(page(3));
    fixture.detectChanges();
    expect(q('[data-testid="catalog-row"]').length).toBe(3);
    expect(text()).toContain('Panther_office_0');
  });

  it('fills the site and use filters from the response', () => {
    listCall().flush(page(1));
    fixture.detectChanges();
    const options = Array.from(q('[data-testid="catalog-site"] option')).map((o) => o.textContent?.trim());
    expect(options).toEqual(['All sites', 'Panther', 'Fox']);
  });

  it('sends the search text as q and returns to page 1', () => {
    listCall().flush(page(1, 60));
    fixture.componentInstance.page.set(2);
    fixture.componentInstance.applySearch(' office ');
    const req = listCall();
    expect(req.request.params.get('q')).toBe('office');
    expect(req.request.params.get('page')).toBe('1');
    req.flush(page(1));
  });

  it('sends site, use and class filters', () => {
    listCall().flush(page(1));
    const c = fixture.componentInstance;
    c.setSite('Fox');
    listCall().flush(page(1));
    c.setUse('Office');
    listCall().flush(page(1));
    c.setClass('High');
    const req = listCall();
    expect(req.request.params.get('site')).toBe('Fox');
    expect(req.request.params.get('use')).toBe('Office');
    expect(req.request.params.get('class')).toBe('High');
    req.flush(page(0));
    fixture.detectChanges();
    expect(q('[data-testid="catalog-empty"]').length).toBe(1);
  });

  it('paginates with the next and previous buttons', () => {
    listCall().flush(page(20, 45));
    fixture.detectChanges();
    expect(q('[data-testid="catalog-page"]')[0].textContent).toContain('Page 1 of 3');
    (q('[data-testid="catalog-next"]')[0] as HTMLButtonElement).click();
    const req = listCall();
    expect(req.request.params.get('page')).toBe('2');
    req.flush(page(20, 45, 2));
    fixture.detectChanges();
    expect(q('[data-testid="catalog-page"]')[0].textContent).toContain('Page 2 of 3');
    expect((q('[data-testid="catalog-prev"]')[0] as HTMLButtonElement).disabled).toBeFalse();
  });

  it('shows a clear "backend not reachable" state instead of crashing', () => {
    listCall().flush('<html>Not found</html>', { status: 404, statusText: 'Not Found' });
    fixture.detectChanges();
    expect(q('[data-testid="backend-unreachable"]').length).toBe(1);
    expect(text()).toContain('Backend not reachable');
    expect(q('[data-testid="catalog-row"]').length).toBe(0);
  });
});
