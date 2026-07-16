import { useEffect, useMemo, useState } from 'react'
import { API_BASE, adminApi } from '../services/api'

const statuses = ['new', 'pending', 'approved', 'confirmed', 'completed', 'cancelled']
const payments = ['unpaid', 'partially_paid', 'paid', 'refunded']
const navItems = ['Dashboard', 'All Bookings', 'Tour Bookings', 'Transfer Bookings', 'Customers', 'Notifications', 'Reports', 'Settings', 'Change Password']

function keyFor(label) {
  return label.toLowerCase().replaceAll(' ', '-')
}

function StatusBadge({ value }) {
  return <span className={`admin-badge admin-badge--${value}`}>{String(value || '').replaceAll('_', ' ')}</span>
}

function Login({ onLogin }) {
  const [form, setForm] = useState({ username: '', password: '' })
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    setLoading(true)
    setError('')
    try {
      await adminApi.login(form)
      onLogin()
      window.history.replaceState(null, '', '/admin/dashboard')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="admin-login">
      <form onSubmit={submit} className="admin-login__box">
        <h1>Zanzibar Utalii Admin</h1>
        <label>Username or email<input value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} required /></label>
        <label>Password<input type={showPassword ? 'text' : 'password'} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required /></label>
        <button type="button" className="admin-secondary" onClick={() => setShowPassword((value) => !value)}>{showPassword ? 'Hide password' : 'Show password'}</button>
        <button disabled={loading}>{loading ? 'Signing in...' : 'Login'}</button>
        {error && <p className="form-error">{error}</p>}
      </form>
    </section>
  )
}

function PasswordForm({ onSaved }) {
  const [form, setForm] = useState({ currentPassword: '', newPassword: '' })
  const [error, setError] = useState('')
  const submit = async (event) => {
    event.preventDefault()
    setError('')
    try {
      await adminApi.changePassword(form)
      setForm({ currentPassword: '', newPassword: '' })
      onSaved()
    } catch (err) {
      setError(err.message)
    }
  }
  return (
    <form onSubmit={submit}>
      <label>Current password<input type="password" value={form.currentPassword} onChange={(e) => setForm({ ...form, currentPassword: e.target.value })} /></label>
      <label>New password<input type="password" value={form.newPassword} onChange={(e) => setForm({ ...form, newPassword: e.target.value })} /></label>
      <button>Change Password</button>
      {error && <p className="form-error">{error}</p>}
    </form>
  )
}

function AdminPanel() {
  const [authed, setAuthed] = useState(false)
  const [checking, setChecking] = useState(true)
  const [stats, setStats] = useState(null)
  const [bookings, setBookings] = useState([])
  const [notifications, setNotifications] = useState({ unreadCount: 0, results: [] })
  const [customers, setCustomers] = useState([])
  const [reports, setReports] = useState(null)
  const [settings, setSettings] = useState(null)
  const [selected, setSelected] = useState(null)
  const [detail, setDetail] = useState(null)
  const [query, setQuery] = useState('')
  const [type, setType] = useState('')
  const [status, setStatus] = useState('')
  const [paymentStatus, setPaymentStatus] = useState('')
  const [sort, setSort] = useState('newest')
  const [activePage, setActivePage] = useState('dashboard')
  const [message, setMessage] = useState('')

  const params = useMemo(() => {
    const search = new URLSearchParams()
    if (query) search.set('q', query)
    if (type) search.set('type', type)
    if (status) search.set('status', status)
    if (paymentStatus) search.set('paymentStatus', paymentStatus)
    if (sort) search.set('sort', sort)
    const value = search.toString()
    return value ? `?${value}` : ''
  }, [query, type, status, paymentStatus, sort])

  const load = async () => {
    const [statsData, bookingsData, notificationData, customersData, reportsData, settingsData] = await Promise.all([
      adminApi.dashboard(),
      adminApi.bookings(params),
      adminApi.notifications(),
      adminApi.customers(),
      adminApi.reports(),
      adminApi.settings(),
    ])
    setStats(statsData)
    setBookings(bookingsData.results || [])
    setNotifications(notificationData)
    setCustomers(customersData.results || [])
    setReports(reportsData)
    setSettings(settingsData.settings)
  }

  useEffect(() => {
    adminApi.profile().then(() => setAuthed(true)).catch(() => setAuthed(false)).finally(() => setChecking(false))
  }, [])

  useEffect(() => {
    if (authed) load().catch((err) => setMessage(err.message))
  }, [authed, params])

  useEffect(() => {
    if (selected) adminApi.booking(selected.type, selected.reference).then(setDetail).catch((err) => setMessage(err.message))
  }, [selected])

  const logout = async () => {
    await adminApi.logout()
    setAuthed(false)
    window.history.replaceState(null, '', '/admin/login')
  }

  const update = async (booking, patch) => {
    await adminApi.updateBooking(booking.type, booking.reference, patch)
    await load()
    setSelected({ type: booking.type, reference: booking.reference })
  }

  const remove = async (booking) => {
    if (!window.confirm(`Are you sure you want to delete booking ${booking.reference}?\n\nThis action cannot be undone.`)) return
    await adminApi.deleteBooking(booking.type, booking.reference)
    setSelected(null)
    setDetail(null)
    await load()
  }

  if (checking) return <div className="admin-loading">Loading...</div>
  if (!authed) return <Login onLogin={() => setAuthed(true)} />

  const visibleBookings = bookings.filter((booking) => {
    if (activePage === 'tour-bookings') return booking.type === 'tour'
    if (activePage === 'transfer-bookings') return booking.type === 'transfer'
    return true
  })
  const statCards = stats ? [
    ['Total', stats.totalBookings], ['New', stats.newBookings], ['Pending', stats.pendingBookings], ['Approved', stats.approvedBookings],
    ['Confirmed', stats.confirmedBookings], ['Completed', stats.completedBookings], ['Cancelled', stats.cancelledBookings], ['Paid', stats.paidBookings],
    ['Unpaid', stats.unpaidBookings], ['Today', stats.todayBookings], ['This Week', stats.weekBookings], ['This Month', stats.monthBookings],
    ['Upcoming', stats.upcomingBookings], ['Tours', stats.tourBookings], ['Transfers', stats.transferBookings],
  ] : []

  return (
    <section className="admin-shell">
      <aside className="admin-sidebar">
        <h2>Zanzibar Utalii</h2>
        {navItems.map((item) => {
          const key = keyFor(item)
          return <button className={activePage === key ? 'admin-nav-active' : ''} key={item} type="button" onClick={() => setActivePage(key)}><span className="admin-nav-icon">?</span>{item}</button>
        })}
        <button onClick={logout}>Logout</button>
      </aside>

      <main className="admin-main">
        <header className="admin-topbar">
          <div><h1>Booking Dashboard</h1><p>Private booking records and customer management.</p></div>
          <button onClick={() => adminApi.markNotifications({ all: true }).then(load)}>Notifications <span>{notifications.unreadCount}</span></button>
        </header>
        {message && <p className="admin-alert">{message}</p>}

        {activePage === 'dashboard' && (
          <>
            <div className="admin-stats">{statCards.map(([label, value]) => <article key={label}><span>{label}</span><strong>{value}</strong></article>)}</div>
            <div className="admin-chart">{stats?.chart?.map((item) => <div key={item.label}><span>{item.label}</span><b style={{ width: `${Math.max(6, item.value * 24)}px` }} /></div>)}</div>
          </>
        )}

        {['dashboard', 'all-bookings', 'tour-bookings', 'transfer-bookings', 'notifications'].includes(activePage) && (
          <section className="admin-card">
            <div className="admin-tools">
              <input placeholder="Search reference, name, email, phone, WhatsApp, tour, hotel, flight" value={query} onChange={(e) => setQuery(e.target.value)} />
              <select value={type} onChange={(e) => setType(e.target.value)}><option value="">All types</option><option value="tour">Tour</option><option value="transfer">Transfer</option></select>
              <select value={status} onChange={(e) => setStatus(e.target.value)}><option value="">All statuses</option>{statuses.map((item) => <option key={item}>{item}</option>)}</select>
              <select value={paymentStatus} onChange={(e) => setPaymentStatus(e.target.value)}><option value="">All payments</option>{payments.map((item) => <option key={item}>{item}</option>)}</select>
              <select value={sort} onChange={(e) => setSort(e.target.value)}><option value="newest">Newest</option><option value="oldest">Oldest</option><option value="travelDate">Travel date</option><option value="customer">Customer</option><option value="price">Highest price</option><option value="lowestPrice">Lowest price</option></select>
              <a className="admin-button" href={`${API_BASE}/admin/bookings/export/${params}`}>Export CSV</a>
            </div>
            <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Reference</th><th>Customer</th><th>Type</th><th>Item</th><th>Travel</th><th>Guests</th><th>Status</th><th>Payment</th><th>Total</th><th>Actions</th></tr></thead><tbody>{visibleBookings.map((booking) => <tr key={`${booking.type}-${booking.reference}`}><td>{booking.reference}</td><td>{booking.customer.fullName}<small>{booking.customer.phone}</small></td><td>{booking.type}</td><td>{booking.tourName || booking.transferType}</td><td>{booking.tourDate || booking.travelDate || 'N/A'}</td><td>{booking.adults ? Number(booking.adults) + Number(booking.children) + Number(booking.infants) : booking.passengers}</td><td><StatusBadge value={booking.bookingStatus} /></td><td><StatusBadge value={booking.paymentStatus} /></td><td>${booking.totalPrice}</td><td><button onClick={() => setSelected(booking)}>View</button><button onClick={() => update(booking, { bookingStatus: 'approved' })}>Approve</button><button onClick={() => update(booking, { bookingStatus: 'confirmed' })}>Confirm</button><button onClick={() => window.open(`https://wa.me/${booking.customer.whatsapp || booking.customer.phone}`, '_blank')}>WhatsApp</button></td></tr>)}</tbody></table>{!visibleBookings.length && <p className="admin-empty">No bookings found.</p>}</div>
          </section>
        )}

        {activePage === 'customers' && <section className="admin-card"><h2>Customers</h2><div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Name</th><th>Email</th><th>Phone</th><th>WhatsApp</th><th>Country</th><th>Bookings</th><th>Total Spent</th><th>Last Booking</th></tr></thead><tbody>{customers.map((customer) => <tr key={customer.id}><td>{customer.fullName}</td><td>{customer.email}</td><td>{customer.phone}</td><td>{customer.whatsapp}</td><td>{customer.country}</td><td>{customer.totalBookings}</td><td>${customer.totalSpent}</td><td>{customer.lastBookingDate ? new Date(customer.lastBookingDate).toLocaleDateString() : 'N/A'}</td></tr>)}</tbody></table></div></section>}

        {activePage === 'reports' && reports && <section className="admin-card"><h2>Reports</h2><div className="admin-stats">{[['Total bookings', reports.totalBookings], ['Tours', reports.tourBookings], ['Transfers', reports.transferBookings], ['Approved', reports.approvedBookings], ['Pending', reports.pendingBookings], ['Cancelled', reports.cancelledBookings], ['Completed', reports.completedBookings], ['Paid amount', `$${reports.totalPaidAmount}`], ['Unpaid amount', `$${reports.totalUnpaidAmount}`]].map(([label, value]) => <article key={label}><span>{label}</span><strong>{value}</strong></article>)}</div><h3>Most booked tours</h3>{reports.mostBookedTours?.map((item) => <p key={item.tour_name}>{item.tour_name}: {item.count}</p>)}</section>}

        {activePage === 'settings' && settings && <section className="admin-card admin-detail"><h2>Settings</h2><label>Company name<input value={settings.companyName} onChange={(e) => setSettings({ ...settings, companyName: e.target.value })} /></label><label>Company email<input value={settings.companyEmail} onChange={(e) => setSettings({ ...settings, companyEmail: e.target.value })} /></label><label>Admin notification email<input value={settings.adminNotificationEmail} onChange={(e) => setSettings({ ...settings, adminNotificationEmail: e.target.value })} /></label><label>Currency<input value={settings.currency} onChange={(e) => setSettings({ ...settings, currency: e.target.value })} /></label><button onClick={() => adminApi.updateSettings(settings).then(() => setMessage('Settings saved.'))}>Save Settings</button></section>}

        {activePage === 'change-password' && <section className="admin-card admin-detail"><h2>Change Password</h2><PasswordForm onSaved={() => setMessage('Password changed.')} /></section>}

        {['dashboard', 'all-bookings', 'tour-bookings', 'transfer-bookings', 'notifications'].includes(activePage) && <section className="admin-grid"><div className="admin-card"><h2>Recent Notifications</h2>{notifications.results.map((item) => <button className="admin-notification" key={item.id} onClick={() => { adminApi.markNotifications({ id: item.id }).then(load); setSelected({ type: item.bookingType, reference: item.bookingReference }) }}><strong>{item.title}</strong><span>{new Date(item.createdAt).toLocaleString()}</span></button>)}</div>{selected && detail && <div className="admin-card admin-detail"><h2>{selected.reference}</h2><p>{detail.booking.customer.fullName} - {detail.booking.customer.phone}</p><p>{detail.booking.tourName || `${detail.booking.pickupLocation} to ${detail.booking.destination}`}</p><div className="admin-actions">{statuses.map((item) => <button key={item} onClick={() => update(detail.booking, { bookingStatus: item })}>{item}</button>)}</div><label>Payment<select value={detail.booking.paymentStatus} onChange={(e) => update(detail.booking, { paymentStatus: e.target.value })}>{payments.map((item) => <option key={item}>{item}</option>)}</select></label><label>Amount paid<input type="number" onBlur={(e) => update(detail.booking, { paymentStatus: detail.booking.paymentStatus, amountPaid: e.target.value })} /></label><label>Admin notes<textarea defaultValue={detail.booking.adminNotes} onBlur={(e) => update(detail.booking, { adminNotes: e.target.value })} /></label><div className="admin-actions"><button onClick={() => adminApi.resend(detail.booking.type, detail.booking.reference).then(() => setMessage('Confirmation email resent.')).catch((err) => setMessage(err.message))}>Email Customer</button><button onClick={() => remove(detail.booking)}>Delete</button><button onClick={() => window.print()}>Print / PDF</button><button onClick={() => window.open(`https://wa.me/${detail.booking.customer.whatsapp || detail.booking.customer.phone}`, '_blank')}>Open WhatsApp</button></div><h3>Status History</h3>{detail.history.map((item) => <p key={item.id}>{item.oldStatus || 'created'} to {item.newStatus} by {item.changedBy || 'system'}</p>)}</div>}</section>}
      </main>
    </section>
  )
}

export default AdminPanel