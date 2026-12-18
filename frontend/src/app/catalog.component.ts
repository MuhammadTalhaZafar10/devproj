import { Component, OnDestroy, OnInit, computed, inject, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { ApiProblem, describeError } from './api-errors';
import { BackendNoticeComponent } from './backend-notice.component';
import { Building, BuildingPage, ClassName } from './models';
import { PredictionApiService } from './prediction-api.service';

export const PER_PAGE = 20;

@Component({
  selector: 'app-catalog',
  standalone: true,
  imports: [DecimalPipe, RouterLink, BackendNoticeComponent],
  template: `
    <main class="wrap page">
      <h1>Building catalog</h1>
      <p class="lede">Browse the buildings of the Building Data Genome Project 2 and classify one of them.</p>

      <form class="filters" (submit)="$event.preventDefault(); applySearch(searchBox.value)" role="search">
        <div class="field">
          <label for="cat-search">Search</label>
          <input #searchBox id="cat-search" type="search" placeholder="Building id" data-testid="catalog-search"
                 [value]="q()" (input)="onSearchInput(searchBox.value)" />
        </div>
        <div class="field">
          <label for="cat-site">Site</label>
          <select id="cat-site" data-testid="catalog-site" [value]="site()" (change)="setSite($any($event.target).value)">
            <option value="">All sites</option>
            @for (s of sites(); track s) { <option [value]="s" [selected]="s === site()">{{ s }}</option> }
          </select>
        </div>
        <div class="field">
          <label for="cat-use">Use type</label>
          <select id="cat-use" data-testid="catalog-use" [value]="use()" (change)="setUse($any($event.target).value)">
            <option value="">All uses</option>
            @for (u of uses(); track u) { <option [value]="u" [selected]="u === use()">{{ u }}</option> }
          </select>
        </div>
        <div class="field">
          <label for="cat-class">Class</label>
          <select id="cat-class" data-testid="catalog-class" [value]="cls()" (change)="setClass($any($event.target).value)">
            <option value="">All classes</option>
            @for (c of classes; track c) { <option [value]="c" [selected]="c === cls()">{{ c }}</option> }
          </select>
        </div>
      </form>

      @if (problem(); as p) {
        @if (p.unreachable) { <app-backend-notice /> } @else { <p class="notice" role="alert">{{ p.message }}</p> }
      } @else if (loading() && !items().length) {
        <p class="muted">Loading buildings…</p>
      } @else {
        <p class="small muted" aria-live="polite" data-testid="catalog-count">
          {{ total() | number }} {{ total() === 1 ? 'building' : 'buildings' }}
        </p>
        <div class="table-scroll">
          <table>
            <caption class="sr-only">Buildings</caption>
            <thead>
              <tr>
                <th scope="col">Building</th>
                <th scope="col">Site</th>
                <th scope="col">Primary use</th>
                <th scope="col" class="num">Area (m²)</th>
                <th scope="col" class="num">kWh/m² a year</th>
                <th scope="col">Class</th>
              </tr>
            </thead>
            <tbody>
              @for (b of items(); track b.building_id) {
                <tr data-testid="catalog-row">
                  <th scope="row"><a [routerLink]="['/catalog', b.building_id]">{{ b.building_id }}</a></th>
                  <td>{{ b.site_id }}</td>
                  <td>{{ b.primary_use }}</td>
                  <td class="num">{{ b.sqm | number: '1.0-0' }}</td>
                  <td class="num">{{ b.eui_kwh_m2_yr | number: '1.0-0' }}</td>
                  <td><span class="class-pill small-pill" [attr.data-class]="b.performance_class">{{ b.performance_class }}</span></td>
                </tr>
              } @empty {
                <tr><td colspan="6" class="muted" data-testid="catalog-empty">No building matches these filters.</td></tr>
              }
            </tbody>
          </table>
        </div>
        @if (pages() > 1) {
          <nav class="pager" aria-label="Pages">
            <button type="button" class="btn btn-quiet" data-testid="catalog-prev" [disabled]="page() <= 1" (click)="goTo(page() - 1)">Previous</button>
            <span class="small muted" data-testid="catalog-page">Page {{ page() }} of {{ pages() }}</span>
            <button type="button" class="btn btn-quiet" data-testid="catalog-next" [disabled]="page() >= pages()" (click)="goTo(page() + 1)">Next</button>
          </nav>
        }
      }
    </main>
  `,
})
export class CatalogComponent implements OnInit, OnDestroy {
  private readonly api = inject(PredictionApiService);
  private timer: ReturnType<typeof setTimeout> | undefined;

  readonly classes: ClassName[] = ['Low', 'Medium', 'High'];
  readonly q = signal('');
  readonly site = signal('');
  readonly use = signal('');
  readonly cls = signal('');
  readonly page = signal(1);

  readonly items = signal<Building[]>([]);
  readonly total = signal(0);
  readonly sites = signal<string[]>([]);
  readonly uses = signal<string[]>([]);
  readonly loading = signal(false);
  readonly problem = signal<ApiProblem | null>(null);

  readonly pages = computed(() => Math.max(1, Math.ceil(this.total() / PER_PAGE)));

  ngOnInit(): void {
    this.load();
  }

  ngOnDestroy(): void {
    clearTimeout(this.timer);
  }

  /** Waits for a pause in typing before asking the API. */
  onSearchInput(value: string): void {
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.applySearch(value), 300);
  }

  applySearch(value: string): void {
    clearTimeout(this.timer);
    this.q.set(value.trim());
    this.page.set(1);
    this.load();
  }

  setSite(v: string): void { this.site.set(v); this.page.set(1); this.load(); }
  setUse(v: string): void { this.use.set(v); this.page.set(1); this.load(); }
  setClass(v: string): void { this.cls.set(v); this.page.set(1); this.load(); }
  goTo(p: number): void { this.page.set(Math.min(Math.max(1, p), this.pages())); this.load(); }

  load(): void {
    this.loading.set(true);
    this.api
      .buildings({ q: this.q(), site: this.site(), use: this.use(), class: this.cls(), page: this.page(), per_page: PER_PAGE })
      .subscribe({
        next: (r: BuildingPage) => {
          this.loading.set(false);
          this.problem.set(null);
          this.items.set(r.items);
          this.total.set(r.total);
          if (r.sites?.length) this.sites.set(r.sites);
          if (r.uses?.length) this.uses.set(r.uses);
        },
        error: (e: unknown) => {
          this.loading.set(false);
          this.problem.set(describeError(e));
        },
      });
  }
}
