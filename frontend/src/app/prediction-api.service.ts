import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Observable, catchError, map, of, switchMap, throwError } from 'rxjs';
import { ApiConfigService } from './api-config.service';
import { AuthService } from './auth.service';
import {
  BuildingDetail, BuildingPage, BuildingQuery, Example, Health, Novelty, Prediction, Results, StoredPrediction,
} from './models';

export interface PredictRequest {
  hourly_kwh: (number | null)[];
  air_temperature?: number[];
  week_start?: string;
}

/** Stored predictions use the PHP field names; the explanation panel and trace views use the ML ones. */
export function toLivePrediction(p: StoredPrediction): Prediction {
  return {
    prediction: p.predicted_class,
    probabilities: p.probabilities,
    model: 'lightgbm',
    explanation: p.explanation,
  };
}

@Injectable({ providedIn: 'root' })
export class PredictionApiService {
  private readonly http = inject(HttpClient);
  private readonly config = inject(ApiConfigService);
  private readonly auth = inject(AuthService);

  /** Static files shipped with the site, so the page renders without a backend. */
  results(): Observable<Results> {
    return this.http.get<Results>('classification_results.json');
  }

  examples(): Observable<Example[]> {
    return this.http.get<Example[]>('cls_examples.json');
  }

  novelty(): Observable<Novelty | null> {
    return this.http.get<Novelty>('cls_novelty_results.json').pipe(catchError(() => of(null)));
  }

  /** Live backend, optional. */
  health(): Observable<Health> {
    return this.config.base$.pipe(switchMap((b) => this.http.get<Health>(`${b}/health`)));
  }

  /**
   * Classifies one week of readings. Signed-in users get the result saved to their history
   * (POST /predictions); anonymous users, or users whose session just expired, use /predict.
   */
  predict(body: PredictRequest): Observable<Prediction> {
    if (this.auth.isLoggedIn()) {
      const saved: { hourly_kwh: (number | null)[]; week_start?: string } = { hourly_kwh: body.hourly_kwh };
      if (body.week_start) saved.week_start = body.week_start;
      return this.config.base$.pipe(
        switchMap((b) => this.http.post<StoredPrediction>(`${b}/predictions`, saved)),
        map(toLivePrediction),
        catchError((e: unknown) =>
          e instanceof HttpErrorResponse && e.status === 401 ? this.predictAnonymously(body) : throwError(() => e),
        ),
      );
    }
    return this.predictAnonymously(body);
  }

  /** Manual path: one number per model feature, posted as a flat object. */
  predictFeatures(features: Record<string, number>): Observable<Prediction> {
    return this.config.base$.pipe(switchMap((b) => this.http.post<Prediction>(`${b}/predict`, features)));
  }

  buildings(query: BuildingQuery): Observable<BuildingPage> {
    const params: Record<string, string> = {};
    for (const [k, v] of Object.entries(query)) {
      if (v !== undefined && v !== null && v !== '') params[k] = String(v);
    }
    return this.config.base$.pipe(switchMap((b) => this.http.get<BuildingPage>(`${b}/buildings`, { params })));
  }

  building(id: string): Observable<BuildingDetail> {
    return this.config.base$.pipe(
      switchMap((b) => this.http.get<BuildingDetail>(`${b}/buildings/${encodeURIComponent(id)}`)),
    );
  }

  classifyBuilding(id: string): Observable<StoredPrediction> {
    return this.config.base$.pipe(
      switchMap((b) => this.http.post<StoredPrediction>(`${b}/predictions`, { building_id: id })),
    );
  }

  predictions(): Observable<StoredPrediction[]> {
    return this.config.base$.pipe(
      switchMap((b) => this.http.get<{ items: StoredPrediction[] }>(`${b}/predictions`)),
      map((r) => r.items),
    );
  }

  private predictAnonymously(body: PredictRequest): Observable<Prediction> {
    return this.config.base$.pipe(switchMap((b) => this.http.post<Prediction>(`${b}/predict`, body)));
  }
}
