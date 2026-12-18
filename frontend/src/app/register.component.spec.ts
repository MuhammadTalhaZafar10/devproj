import { TestBed, ComponentFixture } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Router, provideRouter } from '@angular/router';
import { RegisterComponent } from './register.component';
import { LoginComponent } from './login.component';
import { flushConfig, testUser } from './testing';

function setup<T>(component: new () => T): { fixture: ComponentFixture<T>; http: HttpTestingController; router: Router } {
  localStorage.clear();
  TestBed.configureTestingModule({
    imports: [component],
    providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
  });
  const fixture = TestBed.createComponent(component);
  fixture.detectChanges();
  return { fixture, http: TestBed.inject(HttpTestingController), router: TestBed.inject(Router) };
}

const fill = (root: HTMLElement, testid: string, value: string) => {
  const input = root.querySelector(`[data-testid="${testid}"]`) as HTMLInputElement;
  input.value = value;
  input.dispatchEvent(new Event('input'));
  input.dispatchEvent(new Event('blur'));
};

describe('RegisterComponent', () => {
  afterEach(() => localStorage.clear());

  it('shows validation messages and sends nothing for bad input', () => {
    const { fixture, http } = setup(RegisterComponent);
    const root = fixture.nativeElement as HTMLElement;
    fill(root, 'register-email', 'not-an-email');
    fill(root, 'register-password', 'short');
    (root.querySelector('[data-testid="register-submit"]') as HTMLButtonElement).click();
    fixture.detectChanges();
    const text = root.textContent ?? '';
    expect(text).toContain('Enter your name.');
    expect(text).toContain('Enter a valid email address.');
    expect(text).toContain('at least 8 characters');
    http.expectNone('config.json');
  });

  it('registers with valid input and goes to the catalog', () => {
    const { fixture, http, router } = setup(RegisterComponent);
    const nav = spyOn(router, 'navigateByUrl').and.resolveTo(true);
    const root = fixture.nativeElement as HTMLElement;
    fill(root, 'register-name', 'Ada Lovelace');
    fill(root, 'register-email', 'ada@example.com');
    fill(root, 'register-password', 'longenough');
    (root.querySelector('[data-testid="register-submit"]') as HTMLButtonElement).click();
    flushConfig(http);
    http.expectOne('/api/auth/register').flush({ user: testUser, token: 't' }, { status: 201, statusText: 'Created' });
    expect(nav).toHaveBeenCalledWith('/catalog');
  });

  it('shows the API message when the email is taken', () => {
    const { fixture, http } = setup(RegisterComponent);
    const root = fixture.nativeElement as HTMLElement;
    fill(root, 'register-name', 'Ada');
    fill(root, 'register-email', 'ada@example.com');
    fill(root, 'register-password', 'longenough');
    (root.querySelector('[data-testid="register-submit"]') as HTMLButtonElement).click();
    flushConfig(http);
    http.expectOne('/api/auth/register').flush({ error: 'Email already registered' }, { status: 409, statusText: 'Conflict' });
    fixture.detectChanges();
    expect(root.querySelector('[data-testid="auth-error"]')?.textContent).toContain('Email already registered');
  });
});

describe('LoginComponent', () => {
  afterEach(() => localStorage.clear());

  it('shows the API error for bad credentials', () => {
    const { fixture, http } = setup(LoginComponent);
    const root = fixture.nativeElement as HTMLElement;
    fill(root, 'login-email', 'ada@example.com');
    fill(root, 'login-password', 'wrongpass1');
    (root.querySelector('[data-testid="login-submit"]') as HTMLButtonElement).click();
    flushConfig(http);
    http.expectOne('/api/auth/login').flush({ error: 'Invalid credentials' }, { status: 401, statusText: 'Unauthorized' });
    fixture.detectChanges();
    expect(root.querySelector('[data-testid="auth-error"]')?.textContent).toContain('Invalid credentials');
  });

  it('says the backend is not reachable when there is none', () => {
    const { fixture, http } = setup(LoginComponent);
    const root = fixture.nativeElement as HTMLElement;
    fill(root, 'login-email', 'ada@example.com');
    fill(root, 'login-password', 'whatever1');
    (root.querySelector('[data-testid="login-submit"]') as HTMLButtonElement).click();
    flushConfig(http);
    http.expectOne('/api/auth/login').flush('Not found', { status: 404, statusText: 'Not Found' });
    fixture.detectChanges();
    expect(root.querySelector('[data-testid="auth-error"]')?.textContent).toContain('Backend not reachable');
  });
});
