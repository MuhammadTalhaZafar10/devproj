import { TestBed } from '@angular/core/testing';
import { SiteChartComponent } from './site-chart.component';

describe('SiteChartComponent', () => {
  it('sorts sites by model score and flags the ones the baseline beats', () => {
    const fixture = TestBed.createComponent(SiteChartComponent);
    fixture.componentRef.setInput('sites', [
      { site: 'Gator', buildings: 67, accuracy: 0.16, f1_weighted: 0.05, use_type_f1_weighted: 0.56 },
      { site: 'Lamb', buildings: 145, accuracy: 0.86, f1_weighted: 0.86, use_type_f1_weighted: 0.05 },
    ]);
    fixture.detectChanges();
    const rows: HTMLElement[] = Array.from(fixture.nativeElement.querySelectorAll('.site-row'));
    expect(rows.map((r) => r.textContent!.trim().split(' ')[0])).toEqual(['Lamb', 'Gator']);
    expect(rows[1].classList).toContain('loses');
    expect(fixture.nativeElement.textContent).toContain('on 1 of 2 sites');
  });
});
