import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { AppComponent } from './app.component';
import { AuthService } from './auth.service';
import { testUser } from './testing';

describe('AppComponent shell', () => {
  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      imports: [AppComponent],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    });
  });
  afterEach(() => localStorage.clear());

  const el = (root: HTMLElement, id: string) => root.querySelector(`[data-testid="${id}"]`) as HTMLElement | null;

  it('offers catalog, history and login links to an anonymous visitor', () => {
    const fixture = TestBed.createComponent(AppComponent);
    fixture.detectChanges();
    const root = fixture.nativeElement as HTMLElement;
    expect(el(root, 'nav-catalog')).toBeTruthy();
    expect(el(root, 'nav-history')).toBeTruthy();
    expect(el(root, 'nav-login')).toBeTruthy();
    expect(el(root, 'nav-logout')).toBeNull();
    expect(el(root, 'user-name')).toBeNull();
  });

  it('shows the name and a logout button when logged in, and checks the session once', () => {
    TestBed.inject(AuthService).setSession({ user: testUser, token: 'tok' });
    const fixture = TestBed.createComponent(AppComponent);
    fixture.detectChanges();
    const http = TestBed.inject(HttpTestingController);
    http.expectOne('config.json').flush({ apiBase: '/api' });
    http.expectOne('/api/auth/me').flush({ user: testUser });
    fixture.detectChanges();
    const root = fixture.nativeElement as HTMLElement;
    expect(el(root, 'user-name')?.textContent).toContain('Ada Lovelace');
    expect(el(root, 'nav-logout')).toBeTruthy();
    expect(el(root, 'nav-login')).toBeNull();
  });
});
