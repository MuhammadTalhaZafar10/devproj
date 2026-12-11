import { Component, computed, input } from '@angular/core';
import { featureLabel, featureValue } from './feature-labels';
import { Prediction } from './models';

@Component({
  selector: 'app-explanation',
  standalone: true,
  template: `
    @if (rows().length) {
      <div class="why">
        <h3>Why {{ prediction().prediction }}?</h3>
        <ul>
          @for (r of rows(); track r.feature) {
            <li>
              <span class="why-name">{{ r.label }}</span>
              <span class="why-value">This building {{ r.value }}@if (r.typical) {, typical {{ r.typical }}}</span>
              <span class="why-bar"><i [class.against]="!r.towards" [style.width.%]="r.size"></i></span>
              <span class="why-dir">{{ r.towards ? 'towards' : 'against' }} {{ prediction().prediction }}</span>
            </li>
          }
        </ul>
        <p class="small muted">These are the clues the model leaned on most. They are not proof of what causes the use.</p>
      </div>
    }
  `,
})
export class ExplanationComponent {
  readonly prediction = input.required<Prediction>();

  readonly rows = computed(() => {
    const reasons = this.prediction().explanation ?? [];
    const max = Math.max(...reasons.map((r) => Math.abs(r.impact)), 0) || 1;
    return reasons.map((r) => ({
      feature: r.feature,
      label: featureLabel(r.feature),
      value: featureValue(r.feature, r.value),
      typical: r.typical === null ? '' : featureValue(r.feature, r.typical),
      towards: r.impact >= 0,
      size: Math.max(4, (Math.abs(r.impact) / max) * 100),
    }));
  });
}
