import { NavLink, Outlet } from 'react-router-dom'

const navigation = [
  { to: '/campaigns', label: 'Campaigns' },
  { to: '/line-items', label: 'Line items' },
  { to: '/invoices', label: 'Invoices' },
]

export function AppLayout() {
  return (
    <div className="app-frame">
      <aside className="sidebar">
        <NavLink className="brand" to="/invoices" aria-label="Placements.io Billing home">
          <span className="brand-mark" aria-hidden="true">P</span>
          <span>
            <strong>Placements.io</strong>
            <small>Billing workspace</small>
          </span>
        </NavLink>

        <nav className="primary-nav" aria-label="Primary navigation">
          {navigation.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <p className="sidebar-note">Finance workspace</p>
      </aside>

      <main className="main-content">
        <Outlet />
      </main>
    </div>
  )
}
