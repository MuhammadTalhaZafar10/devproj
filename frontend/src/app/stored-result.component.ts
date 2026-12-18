import { Component, computed, input } from '@angular/core';
import { ExplanationComponent } from './explanation.component';
import { StoredPrediction } from './models';
import { toLivePrediction } from './prediction-api.service';

/** A saved prediction: class, the three probabilities, the actual class and whether the model was right. */
@Component({
  selector: 'app-stored-result',
  standalone: true,
  imports: [ExplanationComponent],
  template: `
    <div class="upload-result" aria-live="polite" data-testid="prediction-result">
      <div>
        <p class="label">Predicted class</p>
        <p class="class-pill" [attr.data-class]="result().predicted_class" data-testid="prediction-class">{{ result().predicted_class }}</p>
        <p class="muted small" data-testid="prediction-probabilities">
          Low {{ pct('Low') }} · Medium {{ pct('Medium') }} · High {{ pct('High') }}
        </p>
        <p class="small" data-testid="prediction-actual">
          @if (result().actual_class) {
            Actual class: <strong>{{ result().actual_class }}</strong> ·
            <span data-testid="prediction-correct">{{ result().correct ? 'Correct' : 'Not correct' }}</span>
          } @else {
            Actual class not known for this input.
          }
        </p>
      </div>
      <app-explanation [prediction]="live()" />
    </div>
  `,
})
export class StoredResultComponent {
  readonly result = input.required<StoredPrediction>();
  readonly live = computed(() => toLivePrediction(this.result()));

  pct(c: 'Low' | 'Medium' | 'High'): string {
    return `${Math.round((this.result().probabilities[c] ?? 0) * 100)}%`;
  }
}
