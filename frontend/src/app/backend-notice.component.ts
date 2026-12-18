import { Component, input } from '@angular/core';

/** Shown instead of a page's data when the API cannot be reached, e.g. on the static GitHub Pages site. */
@Component({
  selector: 'app-backend-notice',
  standalone: true,
  template: `
    <div class="notice" role="alert" data-testid="backend-unreachable">
      <strong>Backend not reachable.</strong>
      {{ detail() || 'This page needs the API. The results page on Home still works from stored files.' }}
    </div>
  `,
})
export class BackendNoticeComponent {
  readonly detail = input('');
}
