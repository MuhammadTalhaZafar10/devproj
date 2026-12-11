import { Component, computed, input } from '@angular/core';
import { Novelty } from './models';

@Component({
  selector: 'app-site-chart',
  standalone: true,
  template: `
    <h3 class="sub">Site by site, with that site held out</h3>
    <p class="lede">
      The model beats the use-type-only baseline on {{ wins() }} of {{ rows().length }} sites. Rows in red are where it
      does not.
    </p>
    <div class="sites" role="list">
      @for (s of rows(); track s.site) {
        <div class="site-row" role="listitem" [class.loses]="s.loses">
          <span class="site-name">{{ s.site }} <span class="muted small">{{ s.buildings }} buildings</span></span>
          <span class="site-bars">
            <span class="site-bar"><i class="model" [style.width.%]="s.model * 100"></i><b>{{ s.model.toFixed(2) }}</b></span>
            <span class="site-bar"><i class="base" [style.width.%]="s.base * 100"></i><b>{{ s.base.toFixed(2) }}</b></span>
          </span>
        </div>
      }
    </div>
    <p class="legend small">
      <span class="key model"></span>Our model
      <span class="key base"></span>Baseline that only knows the building type. Weighted F1, higher is better.
    </p>
  `,
})
export class SiteChartComponent {
  readonly sites = input.required<NonNullable<Novelty['per_site']>>();

  readonly rows = computed(() =>
    this.sites()
      .map((s) => {
        const base = s.use_type_f1_weighted ?? 0;
        return { site: s.site, buildings: s.buildings, model: s.f1_weighted, base, loses: s.f1_weighted <= base };
      })
      .sort((a, b) => b.model - a.model),
  );

  readonly wins = computed(() => this.rows().filter((r) => !r.loses).length);
}
