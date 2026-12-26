import { NavLink } from 'react-router-dom'

export function AuthLayout({ headingId, title, subtitle, children }) {
  return (
    <main className="auth-shell">
      <aside className="brand-panel" aria-label="About Duck Duck Shop">
        <span className="brand-badge">
          <span className="brand-dot" aria-hidden="true" />
          Duck Duck Shop
        </span>
        <h2 className="brand-title">Shop smarter or sell your catalog in one place.</h2>
        <p className="brand-copy">
          Sign in with your verified email or create a Customer or Vendor account backed by JWT
          authentication.
        </p>
        <ul className="brand-highlights">
          <li>
            <strong>Customers</strong>
            Browse multi-vendor catalogs, save shipping addresses, manage your cart, and track
            orders.
          </li>
          <li>
            <strong>Vendors</strong>
            Onboard your storefront with GST &amp; address verification, then manage products,
            images, and SKU variants.
          </li>
        </ul>
      </aside>

      <section className="auth-card" aria-labelledby={headingId}>
        <header className="auth-header">
          <div>
            <h1 id={headingId}>{title}</h1>
            <p className="auth-subtitle">{subtitle}</p>
          </div>
          <nav className="route-switch" aria-label="Authentication pages">
            <NavLink
              to="/login"
              className={({ isActive }) => `route-link${isActive ? ' active' : ''}`}
            >
              Sign in
            </NavLink>
            <NavLink
              to="/signup"
              className={({ isActive }) => `route-link${isActive ? ' active' : ''}`}
            >
              Sign up
            </NavLink>
          </nav>
        </header>

        {children}
      </section>
    </main>
  )
}
