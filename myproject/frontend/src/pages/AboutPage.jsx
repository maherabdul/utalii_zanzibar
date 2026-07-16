import { Link } from 'react-router-dom'
import PageMeta from '../components/PageMeta'
import aboutHeroImage from '../assets/40 - Copy.jpeg'
import aboutGridImage from '../assets/38.jpeg'

const stats = [
  { value: '500+', label: 'Happy Clients' },
  { value: '50+', label: 'Tour Packages' },
  { value: '5+', label: 'Years Experience' },
]

const services = [
  {
    title: 'Beach Tours',
    text: 'Experience Zanzibar beaches, sandbanks, and island escapes through carefully planned coastal tours.',
  },
  {
    title: 'Safari Trips',
    text: 'Discover Tanzania wildlife through well-organised safari journeys across leading parks and reserves.',
  },
  {
    title: 'Transfers',
    text: 'Travel comfortably with reliable airport and hotel transfers supported by friendly local coordination.',
  },
]

function AboutPage() {
  return (
    <>
      <PageMeta
        title="About Us"
        description="Discover Zanzibar Utalii, our story, services, and trusted travel experience."
      />

      <section
        className="about-hero"
        style={{ '--about-hero-image': `url(${aboutHeroImage})` }}
      >
        <div className="container about-hero__content">
          <h1>Discover Zanzibar With Us</h1>
          <p>Your trusted travel partner for meaningful and memorable experiences</p>
        </div>
      </section>

      <section className="section about-page-section">
        <div className="container about-page-container">
          <div className="about-grid">
            <img src={aboutGridImage} alt="Zanzibar ocean experience" />

            <div className="about-text">
              <h2>About Zanzibar Utalii</h2>
              <p>
                Zanzibar Utalii is a professional tourism company offering
                thoughtfully planned travel experiences across Zanzibar and Tanzania. From
                beach holidays to wildlife safaris, we aim to make every journey memorable.
              </p>
              <p>
                We focus on service quality, safety, and guest satisfaction while
                showcasing the best of nature, culture, and coastal adventure.
              </p>
            </div>
          </div>

          <div className="about-stats">
            {stats.map((stat) => (
              <div className="about-stat" key={stat.label}>
                <h2>{stat.value}</h2>
                <p>{stat.label}</p>
              </div>
            ))}
          </div>

          <div className="about-services">
            <h2>What We Offer</h2>
            <div className="about-service-boxes">
              {services.map((service) => (
                <article className="about-service-card" key={service.title}>
                  <h3>{service.title}</h3>
                  <p>{service.text}</p>
                </article>
              ))}
            </div>
          </div>

          <div className="about-cta">
            <h2>Start Your Journey Today</h2>
            <p>Book your experience today and discover Zanzibar with confidence</p>
            <Link className="about-cta__button" to="/tours">
              Book Now
            </Link>
          </div>
        </div>
      </section>
    </>
  )
}

export default AboutPage
