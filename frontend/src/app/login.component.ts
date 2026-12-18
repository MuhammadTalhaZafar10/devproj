import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { describeError } from './api-errors';
import { AuthService } from './auth.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink],
  template: `
    <main class="wrap page narrow">
      <h1>Log in</h1>
      <form [formGroup]="form" (ngSubmit)="submit()" novalidate class="auth-form">
        <div class="field">
          <label for="login-email">Email</label>
          <input id="login-email" type="email" formControlName="email" autocomplete="email" data-testid="login-email"
                 [attr.aria-invalid]="invalid('email')" />
          @if (invalid('email')) { <p class="field-error" role="alert">Enter a valid email address.</p> }
        </div>
        <div class="field">
          <label for="login-password">Password</label>
          <input id="login-password" type="password" formControlName="password" autocomplete="current-password"
                 data-testid="login-password" [attr.aria-invalid]="invalid('password')" />
          @if (invalid('password')) { <p class="field-error" role="alert">Enter your password.</p> }
        </div>
        @if (error(); as e) { <p class="notice" role="alert" data-testid="auth-error">{{ e }}</p> }
        <button type="submit" class="btn" data-testid="login-submit" [disabled]="busy()">
          {{ busy() ? 'Logging in…' : 'Log in' }}
        </button>
        <p class="small muted">No account yet? <a routerLink="/register">Register</a></p>
      </form>
    </main>
  `,
})
export class LoginComponent {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);

  readonly form = inject(FormBuilder).nonNullable.group({
    email: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required]],
  });
  readonly busy = signal(false);
  readonly error = signal<string | null>(null);

  invalid(field: 'email' | 'password'): boolean {
    const c = this.form.controls[field];
    return c.invalid && (c.touched || c.dirty);
  }

  submit(): void {
    this.error.set(null);
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    const { email, password } = this.form.getRawValue();
    this.busy.set(true);
    this.auth.login(email.trim(), password).subscribe({
      next: () => {
        this.busy.set(false);
        const back = this.route.snapshot.queryParamMap.get('returnUrl');
        void this.router.navigateByUrl(back && back.startsWith('/') ? back : '/catalog');
      },
      error: (e: unknown) => {
        this.busy.set(false);
        this.error.set(describeError(e).message);
      },
    });
  }
}
