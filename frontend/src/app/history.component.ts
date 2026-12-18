import { Component, OnInit, inject, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { ApiProblem, describeError } from './api-errors';
import { BackendNoticeComponent } from './backend-notice.component';
import { StoredPrediction } from './models';
import { PredictionApiService } from './prediction-api.service';

@Component({
  selector: 'app-history',
  standalone: true,
  imports: [DecimalPipe, RouterLink, BackendNoticeComponent],
  template: `
    <main class="wrap page">
      <h1>Your predictions</h1>
      <p class="lede">Every classification you saved, newest first.</p>
      @if (problem(); as p) {
        @if (p.unreachable) { <app-backend-notice /> } @else { <p class="notice" role="alert">{{ p.message }}</p> }
      } @else {
       @if (items(); as list) {
        @if (list.length === 0) {
          <p class="muted" data-testid="history-empty">
            Nothing saved yet. Open a <a routerLink="/catalog">building in the catalog</a> and classify it.
          </p>
        } @else {
          <div class="table-scroll">
            <table>
              <caption class="sr-only">Saved predictions, newest first</caption>
              <thead>
                <tr>
                  <th scope="col">When</th>
                  <th scope="col">Building</th>
                  <th scope="col">Predicted</th>
                  <th scope="col" class="num">Confidence</th>
                  <th scope="col">Actual</th>
                  <th scope="col">Result</th>
                </tr>
              </thead>
              <tbody>
                @for (p of list; track p.id) {
                  <tr data-testid="history-row">
                    <td>{{ when(p) }}</td>
                    <td>
                      @if (p.building_id) {
                        <a [routerLink]="['/catalog', p.building_id]">{{ p.building_id }}</a>
                      } @else {
                        <span class="muted">Your own data</span>
                      }
                    </td>
                    <td><span class="class-pill small-pill" [attr.data-class]="p.predicted_class">{{ p.predicted_class }}</span></td>
                    <td class="num">{{ top(p) | number: '1.0-0' }}%</td>
                    <td>{{ p.actual_class ?? '–' }}</td>
                    <td>{{ p.correct === null ? '–' : p.correct ? 'Correct' : 'Not correct' }}</td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        }
       } @else {
        <p class="muted">Loading…</p>
       }
      }
    </main>
  `,
})
export class HistoryComponent implements OnInit {
  private readonly api = inject(PredictionApiService);

  readonly items = signal<StoredPrediction[] | null>(null);
  readonly problem = signal<ApiProblem | null>(null);

  ngOnInit(): void {
    this.api.predictions().subscribe({
      next: (list) => this.items.set(list),
      error: (e: unknown) => this.problem.set(describeError(e)),
    });
  }

  /** The API returns newest first, so the list is shown as received. */
  when(p: StoredPrediction): string {
    return p.created_at.replace('T', ' ').slice(0, 16);
  }

  top(p: StoredPrediction): number {
    return (p.probabilities[p.predicted_class] ?? 0) * 100;
  }
}
