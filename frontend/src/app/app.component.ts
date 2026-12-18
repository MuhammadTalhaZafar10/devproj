import { Component, OnInit, inject } from '@angular/core';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { AuthService } from './auth.service';

/** Shell: top navigation and the routed page. */
@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  template: `
    <nav class="topnav" aria-label="Main">
      <div class="wrap topnav-in">
        <a routerLink="/" class="brand">BDG2 classifier</a>
        <ul>
          <li><a routerLink="/" routerLinkActive="active" [routerLinkActiveOptions]="{ exact: true }" data-testid="nav-home">Home</a></li>
          <li><a routerLink="/catalog" routerLinkActive="active" data-testid="nav-catalog">Catalog</a></li>
          <li><a routerLink="/history" routerLinkActive="active" data-testid="nav-history">History</a></li>
        </ul>
        <div class="topnav-auth">
          @if (auth.user(); as u) {
            <span class="user-name" data-testid="user-name">{{ u.name }}</span>
            <button type="button" class="btn btn-quiet" data-testid="nav-logout" (click)="logout()">Log out</button>
          } @else {
            <a routerLink="/login" routerLinkActive="active" data-testid="nav-login">Log in</a>
            <a routerLink="/register" routerLinkActive="active" data-testid="nav-register">Register</a>
          }
        </div>
      </div>
    </nav>
    <router-outlet />
  `,
})
export class AppComponent implements OnInit {
  readonly auth = inject(AuthService);
  private readonly router = inject(Router);

  ngOnInit(): void {
    // A stored session may be stale. The interceptor ends it on a 401. Offline errors are ignored.
    if (this.auth.isLoggedIn()) this.auth.me().subscribe({ error: () => undefined });
  }

  logout(): void {
    this.auth.logout().subscribe(() => void this.router.navigateByUrl('/'));
  }
}
