import { Routes } from '@angular/router';
import { authGuard } from './auth.guard';

export const routes: Routes = [
  { path: '', pathMatch: 'full', title: 'Building classification', loadComponent: () => import('./home.component').then((m) => m.HomeComponent) },
  { path: 'login', title: 'Log in', loadComponent: () => import('./login.component').then((m) => m.LoginComponent) },
  { path: 'register', title: 'Register', loadComponent: () => import('./register.component').then((m) => m.RegisterComponent) },
  { path: 'catalog', title: 'Catalog', loadComponent: () => import('./catalog.component').then((m) => m.CatalogComponent) },
  { path: 'catalog/:id', title: 'Building', loadComponent: () => import('./building-detail.component').then((m) => m.BuildingDetailComponent) },
  { path: 'history', title: 'History', canActivate: [authGuard], loadComponent: () => import('./history.component').then((m) => m.HistoryComponent) },
  { path: '**', redirectTo: '' },
];
