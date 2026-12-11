import { Component, computed, inject, input, signal } from '@angular/core';
import { parseWeekCsv, WEEK_HOURS } from './csv';
import { ExplanationComponent } from './explanation.component';
import { Example, Prediction } from './models';
import { PredictionApiService } from './prediction-api.service';

@Component({
  selector: 'app-upload',
  standalone: true,
  imports: [ExplanationComponent],
  template: `
    <section aria-labelledby="own">
      <h2 id="own">Try your own building</h2>
      <p class="lede">
        Upload one week of hourly electricity use as a CSV file: {{ hoursNeeded }} readings in kWh, one per row. A
        date column in front is fine.
      </p>
      <div class="upload-row">
        <label class="btn file-btn">
          Choose a CSV file
          <input type="file" accept=".csv,text/csv" class="sr-only" (change)="onFile($event)" />
        </label>
        @if (examples().length) {
          <button type="button" class="btn secondary" (click)="downloadSample()">Download a sample file</button>
        }
        @if (fileName()) { <span class="muted small">{{ fileName() }}</span> }
      </div>

      @if (problem()) { <p class="notice" role="alert">{{ problem() }}</p> }
      @if (busy()) { <p class="muted">Classifying…</p> }

      @if (prediction(); as p) {
        <div class="upload-result" aria-live="polite">
          <div>
            <svg viewBox="0 0 720 140" class="trace-svg" role="img" aria-label="Your week of hourly electricity use">
              <path [attr.d]="path()" class="trace-line" />
            </svg>
            <p class="label">Your week, hour by hour</p>
            <p class="class-pill" [attr.data-class]="p.prediction">{{ p.prediction }}</p>
            <p class="muted small">
              Low {{ pct(p.probabilities['Low']) }} · Medium {{ pct(p.probabilities['Medium']) }} ·
              High {{ pct(p.probabilities['High']) }}
            </p>
          </div>
          <app-explanation [prediction]="p" />
        </div>
      }
    </section>
  `,
})
export class UploadComponent {
  private readonly api = inject(PredictionApiService);

  readonly examples = input<Example[]>([]);
  readonly hoursNeeded = WEEK_HOURS;
  readonly fileName = signal('');
  readonly problem = signal('');
  readonly busy = signal(false);
  readonly prediction = signal<Prediction | null>(null);
  readonly hourly = signal<(number | null)[]>([]);

  readonly path = computed(() => {
    const values = this.hourly();
    const max = Math.max(...values.map((v) => v ?? 0), 1);
    let d = '';
    let pen = false;
    values.forEach((v, i) => {
      if (v === null) { pen = false; return; }
      d += `${pen ? 'L' : 'M'}${((i / (WEEK_HOURS - 1)) * 716 + 2).toFixed(1)},${(134 - (Math.max(v, 0) / max) * 126).toFixed(1)}`;
      pen = true;
    });
    return d;
  });

  async onFile(event: Event): Promise<void> {
    const field = event.target as HTMLInputElement;
    const file = field.files?.[0];
    if (!file) return;
    this.fileName.set(file.name);
    this.prediction.set(null);
    this.problem.set('');
    if (file.size > 1_000_000) {
      this.problem.set('That file is over 1 MB. One week of hourly readings is only a few kilobytes.');
    } else {
      this.classify(await file.text());
    }
    field.value = ''; // lets the same file be chosen again
  }

  classify(text: string): void {
    const week = parseWeekCsv(text);
    if ('error' in week) {
      this.problem.set(week.error);
      return;
    }
    this.hourly.set(week.hourly);
    this.busy.set(true);
    this.api.predict({ hourly_kwh: week.hourly, week_start: week.weekStart }).subscribe({
      next: (p) => { this.busy.set(false); this.prediction.set(p); },
      error: (e) => {
        this.busy.set(false);
        this.problem.set(
          e.status === 0
            ? "Can't reach the backend. Start it with docker compose up -d. On the public website, also allow this site to use apps on your device, then choose the file again."
            : (e.error?.error ?? 'The API rejected this file.'),
        );
      },
    });
  }

  downloadSample(): void {
    const ex = this.examples()[0];
    const start = new Date(`${ex.week_start.slice(0, 10)}T00:00:00Z`).getTime();
    const lines = ex.hourly_kwh.map((v, i) => {
      const stamp = new Date(start + i * 3_600_000).toISOString().slice(0, 16).replace('T', ' ');
      return `${stamp},${v ?? ''}`;
    });
    const url = URL.createObjectURL(new Blob([['timestamp,kwh', ...lines].join('\n')], { type: 'text/csv' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'sample_week.csv';
    a.click();
    URL.revokeObjectURL(url);
  }

  pct(v: number): string {
    return `${Math.round(v * 100)}%`;
  }
}
