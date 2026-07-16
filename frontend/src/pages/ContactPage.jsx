import { useMemo, useState } from 'react'
import PageMeta from '../components/PageMeta'
import contactHero from '../assets/picha.jpeg'

const initialForm = {
  fullName: '',
  email: '',
  message: '',
}

function ContactPage() {
  const [form, setForm] = useState(initialForm)
  const [sent, setSent] = useState(false)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const formsubmitEndpoint = useMemo(
    () =>
      import.meta.env.VITE_FORMSUBMIT_ENDPOINT ||
      'https://formsubmit.co/info@zanzibarutalii.com',
    [],
  )

  const handleChange = (event) => {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
  }

  const handleSubmit = (event) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')

    const payload = new FormData()
    payload.append('_subject', 'New Contact Booking')
    payload.append('_captcha', 'false')
    payload.append('name', form.fullName)
    payload.append('email', form.email)
    payload.append('message', form.message)

    fetch(formsubmitEndpoint, {
      method: 'POST',
      body: payload,
    })
      .then((response) => {
        if (!response.ok) {
          throw new Error('Could not submit the form right now.')
        }
        setSent(true)
        setForm(initialForm)
        setTimeout(() => {
          window.location.reload()
        }, 1200)
      })
      .catch(() => {
        setError('Could not submit the form right now.')
      })
      .finally(() => setSubmitting(false))
  }

  return (
    <>
      <PageMeta
        title="Contact Us"
        description="Contact Zanzibar Utalii for bookings, travel guidance, and personalised Zanzibar trip planning."
      />

      <section className="contact-hero" style={{ '--contact-hero-image': `url(${contactHero})` }}>
        <div className="container contact-hero__content">
          <h1>Contact Us</h1>
        </div>
      </section>

      <section className="section contact-page-section">
        <div className="container contact-page-container">
          <div className="contact-page-grid">
            <div className="contact-form-box">
              <h2>Send Us a Message</h2>

              <form className="contact-page-form" onSubmit={handleSubmit}>
                <div className="contact-form-group">
                  <label htmlFor="fullName">Full Name</label>
                  <input
                    id="fullName"
                    name="fullName"
                    type="text"
                    value={form.fullName}
                    onChange={handleChange}
                    required
                    autoComplete="name"
                  />
                </div>

                <div className="contact-form-group">
                  <label htmlFor="email">Email Address</label>
                  <input
                    id="email"
                    name="email"
                    type="email"
                    value={form.email}
                    onChange={handleChange}
                    required
                    autoComplete="email"
                  />
                </div>

                <div className="contact-form-group">
                  <label htmlFor="message">Message</label>
                  <textarea
                    id="message"
                    name="message"
                    rows="5"
                    value={form.message}
                    onChange={handleChange}
                    required
                  />
                </div>

                <button className="contact-submit-btn" type="submit" disabled={submitting}>
                  {submitting ? 'Sending…' : 'Send Message'}
                </button>

                {sent ? (
                  <p className="form-success">Your message has been sent successfully.</p>
                ) : null}
                {error ? <p className="form-error">{error}</p> : null}
              </form>
            </div>

            <div className="contact-info-box">
              <h2>Contact Information</h2>

              <div className="contact-info-item">
                <strong>Phone:</strong>
                <p>+255 700 000 000</p>
              </div>

              <div className="contact-info-item">
                <strong>Email:</strong>
                <p>info@zanzibarutalii.com</p>
              </div>

              <div className="contact-info-item">
                <strong>Location:</strong>
                <p>Zanzibar, Tanzania</p>
              </div>

              <div className="contact-info-item">
                <strong>Working Hours:</strong>
                <p>Mon - Sun: 8:00 AM - 8:00 PM</p>
              </div>
            </div>
          </div>

          <div className="contact-map-box">
            <iframe
              title="Zanzibar map"
              src="https://www.google.com/maps?q=Zanzibar&output=embed"
              loading="lazy"
              referrerPolicy="no-referrer-when-downgrade"
            />
          </div>
        </div>
      </section>
    </>
  )
}

export default ContactPage
