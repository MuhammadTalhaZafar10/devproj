import { Component, computed, input } from '@angular/core';

const W = 720;
const H = 160;
const PAD = { l: 44, r: 8, t: 8, b: 22 };

/** One week of hourly readings as a line, with a gridline per day. */
@Component({
  selector: 'app-week-chart',
  standalone: true,
  template: `
    <svg [attr.viewBox]="'0 0 ' + w + ' ' + h" class="trace-svg" role="img" [attr.aria-label]="label()">
      @for (t of yTicks(); track t.label) {
        <line [attr.x1]="pad.l" [attr.x2]="w - pad.r" [attr.y1]="t.y" [attr.y2]="t.y" class="grid" />
        <text [attr.x]="pad.l - 6" [attr.y]="t.y + 4" text-anchor="end" class="axis">{{ t.label }}</text>
      }
      @for (d of days(); track d.i) {
        <line [attr.x1]="d.x" [attr.x2]="d.x" [attr.y1]="pad.t" [attr.y2]="h - pad.b" class="grid" />
        <text [attr.x]="d.x + 4" [attr.y]="h - 6" class="axis">Day {{ d.i + 1 }}</text>
      }
      <path [attr.d]="path()" class="trace-line" data-testid="week-chart-line" />
    </svg>
    <p class="axis-note muted">Hourly electricity use in kWh, 168 hours from {{ weekStart() || 'the start of the week' }}.</p>
  `,
})
export class WeekChartComponent {
  readonly hourly = input.required<number[]>();
  readonly weekStart = input('');

  readonly w = W;
  readonly h = H;
  readonly pad = PAD;

  readonly label = computed(() => `Hourly electricity use over ${this.hourly().length} hours`);

  private readonly yMax = computed(() => {
    const m = Math.max(...this.hourly().filter((v) => Number.isFinite(v)), 1);
    const pow = Math.pow(10, Math.floor(Math.log10(m)));
    return Math.ceil(m / pow) * pow;
  });

  readonly path = computed(() => {
    const n = Math.max(this.hourly().length - 1, 1);
    const max = this.yMax();
    let d = '';
    let pen = false;
    this.hourly().forEach((v, i) => {
      if (!Number.isFinite(v)) {
        pen = false;
        return;
      }
      const x = PAD.l + (i / n) * (W - PAD.l - PAD.r);
      const y = PAD.t + (1 - v / max) * (H - PAD.t - PAD.b);
      d += `${pen ? 'L' : 'M'}${x.toFixed(1)},${y.toFixed(1)}`;
      pen = true;
    });
    return d;
  });

  readonly days = computed(() =>
    Array.from({ length: 7 }, (_, i) => ({ i, x: PAD.l + (i / 7) * (W - PAD.l - PAD.r) })),
  );

  readonly yTicks = computed(() =>
    [0, 0.5, 1].map((f) => ({
      label: Math.round(this.yMax() * f).toLocaleString(),
      y: PAD.t + (1 - f) * (H - PAD.t - PAD.b),
    })),
  );
}
