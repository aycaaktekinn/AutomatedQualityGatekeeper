import { useEffect, useState } from 'react'
import { api, UNAUTHORIZED_EVENT, type User } from './api'
import { Icon } from './components'
import { AnalysisPage } from './pages/AnalysisPage'
import { AuthPage } from './pages/AuthPage'
import { HomePage } from './pages/HomePage'
import { APP_VERSION, REPO_URL } from './constants'
import { useTheme } from './theme'

// Minimal hash routing: #/ and #/analyses/<id>. No router dependency needed (D8).
function useRoute(): string {
  const [hash, setHash] = useState(window.location.hash)
  useEffect(() => {
    const onChange = () => {
      setHash(window.location.hash)
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return hash.replace(/^#/, '') || '/'
}

// undefined while the session is being checked, null when signed out.
function useSession() {
  const [user, setUser] = useState<User | null | undefined>(undefined)
  useEffect(() => {
    api.me().then(setUser).catch(() => setUser(null))
    const signedOut = () => setUser(null)
    window.addEventListener(UNAUTHORIZED_EVENT, signedOut)
    return () => window.removeEventListener(UNAUTHORIZED_EVENT, signedOut)
  }, [])
  const signOut = async () => {
    await api.logout().catch(() => undefined)
    setUser(null)
    window.location.hash = '#/'
  }
  return { user, setUser, signOut }
}

function Header({ user, onSignOut }: { user: User | null | undefined; onSignOut: () => void }) {
  const [theme, toggleTheme] = useTheme()
  return (
    <header className="topbar">
      <div className="topbar-inner">
        <a href="#/" className="brand">
          <span className="brand-mark" aria-hidden="true">QG</span>
          <span className="brand-name">Quality Gatekeeper</span>
        </a>
        <span className="chip mono hide-sm">ISO/IEC 25010</span>
        <span className="chip mono hide-sm">{APP_VERSION}</span>
        <nav className="nav" aria-label="Main">
          {user && <a href="#/" className="nav-primary">New analysis</a>}
          <a href={`${REPO_URL}#readme`} target="_blank" rel="noreferrer noopener" className="hide-sm">Docs</a>
          <a href={REPO_URL} target="_blank" rel="noreferrer noopener" className="hide-sm">GitHub</a>
          {user && (
            <>
              <span className="chip mono" data-testid="current-user" title="Signed in">{user.username}</span>
              <button type="button" className="btn btn-ghost btn-sm" data-testid="sign-out" onClick={onSignOut}>
                Sign out
              </button>
            </>
          )}
          <button className="icon-btn" onClick={toggleTheme} aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}>
            <Icon name={theme === 'dark' ? 'sun' : 'moon'} />
          </button>
        </nav>
      </div>
    </header>
  )
}

function Footer() {
  return (
    <footer className="footer">
      <div className="footer-inner">
        <p className="mono small">Analysed code is never executed. ISO/IEC 25010 based static code analysis.</p>
        <p className="small">
          Analysers: Radon, Lizard, Ruff, Bandit ·{' '}
          <a href={REPO_URL} target="_blank" rel="noreferrer noopener">Source on GitHub</a>
        </p>
      </div>
    </footer>
  )
}

function Page({ route, user, onSignedIn }: { route: string; user: User | null | undefined;
                                              onSignedIn: (user: User) => void }) {
  if (user === undefined) return <p className="muted loading">Loading…</p>
  if (user === null) return <AuthPage onSignedIn={onSignedIn} />
  const match = route.match(/^\/analyses\/([0-9a-f-]{36})$/)
  // key: a different user never sees the previous user's page state.
  return match ? <AnalysisPage key={user.username} id={match[1]} /> : <HomePage key={user.username} />
}

export default function App() {
  const route = useRoute()
  const { user, setUser, signOut } = useSession()
  return (
    <>
      <Header user={user} onSignOut={signOut} />
      <main className="container"><Page route={route} user={user} onSignedIn={setUser} /></main>
      <Footer />
    </>
  )
}
