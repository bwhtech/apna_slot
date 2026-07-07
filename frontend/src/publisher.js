import { reactive } from 'vue'
import { call } from 'frappe-ui'

// Cached publisher session shared across the /manage app.
export const session = reactive({
  loaded: false,
  authenticated: false,
  isPublisher: false,
  user: null,
  fullName: '',
})

const api = (name) => `apna_slot.api.publisher.${name}`

export async function loadSession() {
  if (session.loaded) return session
  const info = await call(api('get_current_publisher'))
  Object.assign(session, {
    loaded: true,
    authenticated: !!info.authenticated,
    isPublisher: !!info.is_publisher,
    user: info.user || null,
    fullName: info.full_name || '',
  })
  return session
}

// Auth gate: log in if guest, self-assign the Venue Publisher role otherwise.
export async function ensurePublisher() {
  await loadSession()
  if (!session.authenticated) {
    const target = window.location.pathname + window.location.search
    window.location.href = `/login?redirect-to=${encodeURIComponent(target)}`
    return false
  }
  if (!session.isPublisher) {
    await call(api('become_publisher'))
    session.isPublisher = true
  }
  return true
}

export const publishVenue = (venue) => call(api('publish_venue'), { venue })
export const unpublishVenue = (venue) => call(api('unpublish_venue'), { venue })
