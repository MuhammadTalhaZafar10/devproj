import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { describeError } from './api-errors';
import { AuthService } from './auth.service';

@Component({
  selector: 'app-register',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink],
  template: `
    <main class="wrap page narrow">
      <h1>Create an account</h1>
      <p class="lede">An account lets you classify catalog buildings and keep a history of your predictions.</p>
      <form [formGroup]="form" (ngSubmit)="submit()" novalidate class="auth-form">
        <div class="field">
          <label for="reg-name">Name</label>
          <input id="reg-name" type="text" formControlName="name" autocomplete="name" data-testid="register-name"
                 [attr.aria-invalid]="invalid('name')" />
          @if (invalid('name')) { <p class="field-error" role="alert">Enter your name.</p> }
        </div>
        <div class="field">
          <label for="reg-email">Email</label>
          <input id="reg-email" type="email" formControlName="email" autocomplete="email" data-testid="register-email"
                 [attr.aria-invalid]="invalid('email')" />
          @if (invalid('email')) { <p class="field-error" role="alert">Enter a valid email address.</p> }
        </div>
        <div class="field">
          <label for="reg-password">Password</label>
          <input id="reg-password" type="password" formControlName="password" autocomplete="new-password"
                 data-testid="register-password" [attr.aria-invalid]="invalid('password')" />
          @if (invalid('password')) { <p class="field-error" role="alert">The password needs at least 8 characters.</p> }
        </div>
        @if (error(); as e) { <p class="notice" role="alert" data-testid="auth-error">{{ e }}</p> }
        <button type="submit" class="btn" data-testid="register-submit" [disabled]="busy()">
          {{ busy() ? 'Creating account…' : 'Register' }}
        </button>
        <p class="small muted">Already registered? <a routerLink="/login">Log in</a></p>
      </form>
    </main>
  `,
})
export class RegisterComponent {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);

  readonly form = inject(FormBuilder).nonNullable.group({
    name: ['', [Validators.required, Validators.pattern(/\S/)]],
    email: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required, Validators.minLength(8)]],
  });
  readonly busy = signal(false);
  readonly error = signal<string | null>(null);

  invalid(field: 'name' | 'email' | 'password'): boolean {
    const c = this.form.controls[field];
    return c.invalid && (c.touched || c.dirty);
  }

  submit(): void {
    this.error.set(null);
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    const { name, email, password } = this.form.getRawValue();
    this.busy.set(true);
    this.auth.register(name.trim(), email.trim(), password).subscribe({
      next: () => {
        this.busy.set(false);
        void this.router.navigateByUrl('/catalog');
      },
      error: (e: unknown) => {
        this.busy.set(false);
        this.error.set(describeError(e).message);
      },
    });
  }
}
