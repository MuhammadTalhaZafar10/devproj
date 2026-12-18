import { Component, OnInit, inject, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { ApiProblem, describeError } from './api-errors';
import { AuthService } from './auth.service';
import { BackendNoticeComponent } from './backend-notice.component';
import { BuildingDetail, StoredPrediction } from './models';
import { PredictionApiService } from './prediction-api.service';
import { StoredResultComponent } from './stored-result.component';
import { WeekChartComponent } from './week-chart.component';

@Component({
  selector: 'app-building-detail',
  standalone: true,
  imports: [DecimalPipe, RouterLink, BackendNoticeComponent, WeekChartComponent, StoredResultComponent],
  template: `
    <main class="wrap page">
      <p class="small"><a routerLink="/catalog">&larr; Back to the catalog</a></p>
      @if (problem(); as p) {
        @if (p.unreachable) { <app-backend-notice /> } @else { <p class="notice" role="alert">{{ p.message }}</p> }
      } @else {
       @if (building(); as b) {
        <h1 data-testid="building-title">{{ b.building_id }}</h1>
        <dl class="facts building-facts">
          <div><dt>Site</dt><dd>{{ b.site_id }}</dd></div>
          <div><dt>Primary use</dt><dd>{{ b.primary_use }}</dd></div>
          <div><dt>Floor area</dt><dd>{{ b.sqm | number: '1.0-0' }} m²</dd></div>
          <div><dt>Use per m² and year</dt><dd>{{ b.eui_kwh_m2_yr | number: '1.0-0' }} kWh</dd></div>
          <div><dt>Class</dt><dd><span class="class-pill" [attr.data-class]="b.performance_class">{{ b.performance_class }}</span></dd></div>
        </dl>
        <section aria-labelledby="week">
          <h2 id="week">Sample week</h2>
          <app-week-chart [hourly]="b.sample_week.hourly_kwh" [weekStart]="b.sample_week.week_start" />
        </section>
        <section aria-labelledby="classify">
          <h2 id="classify">Classify this building</h2>
          <p class="lede">The model reads the sample week above and predicts Low, Medium or High use. The result is saved to your history.</p>
          <button type="button" class="btn" data-testid="classify-button" [disabled]="busy()" (click)="classify(b)">
            {{ busy() ? 'Classifying…' : 'Classify this building' }}
          </button>
          @if (needLogin()) {
            <p class="notice" role="alert" data-testid="login-required">
              Please <a routerLink="/login" [queryParams]="{ returnUrl: '/catalog/' + b.building_id }">log in</a> or
              <a routerLink="/register">register</a> to classify a building.
            </p>
          }
          @if (classifyProblem(); as c) {
            <p class="notice" role="alert" data-testid="classify-error">{{ c }}</p>
          }
          @if (result(); as r) { <app-stored-result [result]="r" /> }
        </section>
       } @else {
        <p class="muted">Loading building…</p>
       }
      }
    </main>
  `,
})
export class BuildingDetailComponent implements OnInit {
  private readonly api = inject(PredictionApiService);
  private readonly auth = inject(AuthService);
  private readonly route = inject(ActivatedRoute);

  readonly building = signal<BuildingDetail | null>(null);
  readonly problem = signal<ApiProblem | null>(null);
  readonly result = signal<StoredPrediction | null>(null);
  readonly busy = signal(false);
  readonly needLogin = signal(false);
  readonly classifyProblem = signal<string | null>(null);

  ngOnInit(): void {
    const id = this.route.snapshot.paramMap.get('id') ?? '';
    this.api.building(id).subscribe({
      next: (b) => this.building.set(b),
      error: (e: unknown) => this.problem.set(describeError(e)),
    });
  }

  classify(b: BuildingDetail): void {
    this.classifyProblem.set(null);
    this.result.set(null);
    if (!this.auth.isLoggedIn()) {
      this.needLogin.set(true);
      return;
    }
    this.needLogin.set(false);
    this.busy.set(true);
    this.api.classifyBuilding(b.building_id).subscribe({
      next: (r) => {
        this.busy.set(false);
        this.result.set(r);
      },
      error: (e: unknown) => {
        this.busy.set(false);
        // A 401 means the interceptor just ended an expired session.
        if (!this.auth.isLoggedIn()) this.needLogin.set(true);
        else this.classifyProblem.set(describeError(e).message);
      },
    });
  }
}
