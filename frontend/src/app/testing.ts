import { HttpTestingController } from '@angular/common/http/testing';
import { Building, BuildingDetail, StoredPrediction, User } from './models';

/** Answers the one-off config.json request that precedes the first API call. */
export function flushConfig(http: HttpTestingController, apiBase = '/api'): void {
  http.expectOne('config.json').flush({ apiBase });
}

export const testUser: User = { id: 1, name: 'Ada Lovelace', email: 'ada@example.com' };

export const testBuilding = (id: string, cls: 'Low' | 'Medium' | 'High' = 'Medium'): Building => ({
  building_id: id, site_id: 'Panther', primary_use: 'Education', sqm: 1200.4, performance_class: cls, eui_kwh_m2_yr: 120.2,
});

export const testDetail = (id: string): BuildingDetail => ({
  ...testBuilding(id),
  sample_week: { week_start: '2017-03-06', hourly_kwh: Array.from({ length: 168 }, (_, i) => 10 + (i % 24)) },
});

export const testPrediction = (id: number, over: Partial<StoredPrediction> = {}): StoredPrediction => ({
  id, building_id: 'Panther_office_Lee', predicted_class: 'Medium',
  probabilities: { Low: 0.1, Medium: 0.7, High: 0.2 }, actual_class: 'Medium', correct: true,
  explanation: [], created_at: '2026-12-18T10:00:00Z', ...over,
});
