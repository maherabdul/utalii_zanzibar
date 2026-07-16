import { forwardRef, useImperativeHandle, useMemo, useState, useRef } from 'react'
import { submitTourBooking } from '../services/api'

const DEFAULT_ENDPOINT = ''

const BookingForm = forwardRef(function BookingForm(
  {
    endpoint,
    subject = 'New Booking Request',
    fields = [],
    hiddenFields = {},
    buttonText = 'Send Booking',
    adultPrice = 0,
    isSafari = false,
    formClassName,
  },
  ref,
) {
  const [status, setStatus] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [values, setValues] = useState(
    fields.reduce((acc, field) => ({ ...acc, [field.name]: field.value ?? '' }), {}),
  )

  const targetEndpoint = useMemo(() => endpoint || DEFAULT_ENDPOINT, [endpoint])
  const adultDiscount = isSafari ? 20 : 10
  const adultRate = Math.max(Number(adultPrice || 0) - adultDiscount, 0)
  const kidsRate = Math.max(adultRate - 10, 0)
  const adultCount = Number(values.adults) || 0
  const kidsCount = Number(values.kids) || 0
  const totalAdult = adultCount * adultRate
  const totalKids = kidsCount * kidsRate
  const totalCost = totalAdult + totalKids
  const showSummary = Boolean(adultPrice && adultRate > 0)

  const handleChange = (event) => {
    const { name, value } = event.target
    setValues((current) => ({ ...current, [name]: value }))
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    if (submitting) return
    setSubmitting(true)
    setStatus('Sending booking...')

    try {
      const result = await submitTourBooking({
        fullName: values.fullName || values.name || values.customerName || '',
        email: values.email || '',
        phone: values.phone || '',
        whatsapp: values.whatsapp || '',
        country: values.country || '',
        tourName: hiddenFields.tourName || subject,
        tourDate: values.tourDate || values.date || '',
        adults: values.adults || 1,
        children: values.children || values.kids || 0,
        infants: values.infants || 0,
        hotelOrPickup: values.hotelOrPickup || values.pickup || '',
        preferredPickupTime: values.preferredPickupTime || values.time || '',
        totalPrice: totalCost,
        paymentMethod: values.paymentMethod || 'Pay on arrival',
        specialRequests: values.message || values.specialRequests || '',
      })
      setValues(fields.reduce((acc, field) => ({ ...acc, [field.name]: field.value ?? '' }), {}))
      setStatus(`Booking sent successfully. Reference: ${result.reference}`)
      setTimeout(() => {
        setStatus('')
      }, 3000)
    } catch (error) {
      setStatus(error.message || 'Network error, please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  const innerRef = useRef(null)
  useImperativeHandle(ref, () => innerRef.current)

  return (
    <form ref={innerRef} className={formClassName ?? 'transfers-booking-form'} onSubmit={handleSubmit}>
      {fields.map((field) => (
        <div className="transfers-form-group" key={field.name}>
          {field.label && <label htmlFor={field.name}>{field.label}</label>}
          {field.type === 'textarea' ? (
            <textarea
              id={field.name}
              name={field.name}
              rows={field.rows ?? 4}
              value={values[field.name]}
              onChange={handleChange}
              placeholder={field.placeholder}
              required={field.required}
              autoComplete={field.autocomplete ?? 'off'}
            />
          ) : field.options ? (
            <select
              id={field.name}
              name={field.name}
              value={values[field.name]}
              onChange={handleChange}
              required={field.required}
            >
              {field.options.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          ) : (
            <input
              id={field.name}
              name={field.name}
              type={field.type ?? 'text'}
              value={values[field.name]}
              onChange={handleChange}
              placeholder={field.placeholder}
              required={field.required}
              min={field.min}
              max={field.max}
              autoComplete={field.autocomplete ?? 'off'}
            />
          )}
        </div>
      ))}

      {showSummary && (
        <div className="booking-summary">
          <h4>Booking Summary</h4>
          <p>Adult rate: ${adultRate.toFixed(2)} per person</p>
          <p>Kids rate: ${kidsRate.toFixed(2)} per person</p>
          <p>
            {adultCount} adult(s) + {kidsCount} kid(s) = ${totalCost.toFixed(2)}
          </p>
          <small>
            Safari discount: ${adultDiscount} per adult applied; kids get $10 less than adults.
          </small>
        </div>
      )}

      <button className="transfers-submit-btn" type="submit" disabled={submitting}>
        {submitting ? 'Sending...' : buttonText}
      </button>

      {status && <p className="form-success">{status}</p>}
  </form>
)
})

export default BookingForm
