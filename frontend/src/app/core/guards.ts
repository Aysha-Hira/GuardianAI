import { inject } from '@angular/core'
import { type CanActivateFn, RedirectCommand, Router } from '@angular/router'
import { AuthService } from './auth.service'

export const protectedGuard: CanActivateFn = (_route, state) => {
  const auth = inject(AuthService)
  const router = inject(Router)
  if (auth.isAuthenticated()) return true

  const pending = auth.pendingEmail()
  const target = pending
    ? router.createUrlTree(['/verify-email'], { queryParams: { email: pending } })
    : router.parseUrl('/login')
  return new RedirectCommand(target, { replaceUrl: true, state: { from: state.url } })
}

export const guestGuard: CanActivateFn = (_route, state) => {
  const auth = inject(AuthService)
  const router = inject(Router)
  const path = state.url.split('?')[0]
  const isInvitationSignup = path === '/signup' && state.root.queryParamMap.has('code')

  if (auth.isAuthenticated()) {
    if (isInvitationSignup) {
      // Invitation links are often opened in a browser where an administrator
      // is already signed in. End that session before rendering the joiner's
      // prefilled sign-up form instead of redirecting back to the current user.
      return auth.logout().then(() => true)
    }
    const from = (router.getCurrentNavigation()?.extras.state?.['from'] as string | undefined) ?? '/'
    return new RedirectCommand(router.parseUrl(from), { replaceUrl: true })
  }

  const pending = auth.pendingEmail()
  if (
    pending &&
    !(path === '/signup' && state.root.queryParamMap.has('code')) &&
    !path.startsWith('/verify-email') &&
    path !== '/reset-password' &&
    path !== '/login'
  ) {
    return new RedirectCommand(
      router.createUrlTree(['/verify-email'], { queryParams: { email: pending } }),
      { replaceUrl: true },
    )
  }
  return true
}

export const verifyEmailGuard: CanActivateFn = (route) => {
  const auth = inject(AuthService)
  const router = inject(Router)
  if (auth.isAuthenticated()) return new RedirectCommand(router.parseUrl('/'), { replaceUrl: true })
  if (!auth.pendingEmail() && !route.queryParamMap.get('email')) {
    return new RedirectCommand(router.parseUrl('/login'), { replaceUrl: true })
  }
  return true
}

export const adminGuard: CanActivateFn = () => {
  const auth = inject(AuthService)
  const router = inject(Router)
  if (auth.isAdmin()) return true
  return new RedirectCommand(router.createUrlTree(['/'], { queryParams: { denied: 1 } }), { replaceUrl: true })
}
