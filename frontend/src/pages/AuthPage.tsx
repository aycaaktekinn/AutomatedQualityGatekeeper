import { useState, type FormEvent } from 'react'
import { api, type User } from '../api'
import { Icon } from '../components'

type Mode = 'login' | 'register'

// Same rules as the backend (RegisterRequest), checked early for a clear message.
const USERNAME = /^[A-Za-z0-9_.-]{3,32}$/
const MIN_PASSWORD = 8

function validate(mode: Mode, username: string, password: string, confirm: string): string | null {
  if (mode === 'login') return username && password ? null : 'Enter your username and password.'
  if (!USERNAME.test(username)) return 'Username: 3–32 characters, letters, digits, dot, dash or underscore.'
  if (password.length < MIN_PASSWORD) return `Password: at least ${MIN_PASSWORD} characters.`
  if (password !== confirm) return 'The two passwords do not match.'
  return null
}

function Field(props: { id: string; label: string; type: string; value: string; autoComplete: string;
                        onChange: (value: string) => void; hint?: string }) {
  return (
    <div className="field">
      <label htmlFor={props.id}>{props.label}</label>
      <input id={props.id} data-testid={props.id} type={props.type} value={props.value}
             autoComplete={props.autoComplete} onChange={(e) => props.onChange(e.target.value)}
             aria-describedby={props.hint ? `${props.id}-hint` : undefined} />
      {props.hint && <span id={`${props.id}-hint`} className="muted small">{props.hint}</span>}
    </div>
  )
}

function useAuthForm(onSignedIn: (user: User) => void) {
  const [mode, setMode] = useState<Mode>('login')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  function switchMode(next: Mode) {
    setMode(next)
    setError(null)
    setPassword('')
    setConfirm('')
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    const name = username.trim()
    const problem = validate(mode, name, password, confirm)
    setError(problem)
    if (problem) return
    setBusy(true)
    try {
      onSignedIn(mode === 'register' ? await api.register(name, password) : await api.login(name, password))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong.')
    } finally {
      setBusy(false)
    }
  }

  return { mode, switchMode, username, setUsername, password, setPassword, confirm, setConfirm, error, busy, submit }
}

const TEXT = {
  login: { title: 'Sign in', submit: 'Sign in', passwordAutoComplete: 'current-password' },
  register: { title: 'Create an account', submit: 'Create account', passwordAutoComplete: 'new-password' },
}

function ModeTabs({ mode, onChange }: { mode: Mode; onChange: (mode: Mode) => void }) {
  return (
    <div className="tabs" role="tablist" aria-label="Account">
      {(['login', 'register'] as Mode[]).map((m) => (
        <button key={m} type="button" role="tab" aria-selected={mode === m} className={`tab ${mode === m ? 'active' : ''}`}
                data-testid={`tab-${m}`} onClick={() => onChange(m)}>{TEXT[m].submit}</button>
      ))}
    </div>
  )
}

export function AuthPage({ onSignedIn }: { onSignedIn: (user: User) => void }) {
  const form = useAuthForm(onSignedIn)
  const registering = form.mode === 'register'
  const text = TEXT[form.mode]
  return (
    <section className="auth">
      <div className="hero">
        <span className="chip mono"><Icon name="shield" size={14} /> Your analyses are private to your account</span>
        <h1>{text.title}</h1>
        <p className="lead">Sign in to analyse repositories. Only you can see the analyses you start.</p>
      </div>
      <form className="card auth-card" onSubmit={form.submit} noValidate aria-label={text.submit}>
        <ModeTabs mode={form.mode} onChange={form.switchMode} />
        <Field id="username" label="Username" type="text" value={form.username} onChange={form.setUsername}
               autoComplete="username" hint={registering ? '3–32 characters: letters, digits, . _ -' : undefined} />
        <Field id="password" label="Password" type="password" value={form.password} onChange={form.setPassword}
               autoComplete={text.passwordAutoComplete}
               hint={registering ? `At least ${MIN_PASSWORD} characters` : undefined} />
        {registering && (
          <Field id="confirm" label="Repeat password" type="password" value={form.confirm} onChange={form.setConfirm}
                 autoComplete="new-password" />
        )}
        {form.error && <p className="form-error" role="alert" data-testid="auth-error">{form.error}</p>}
        <button type="submit" className="btn btn-primary btn-block" data-testid="auth-submit" disabled={form.busy}>
          {form.busy ? 'Please wait…' : text.submit}
        </button>
      </form>
    </section>
  )
}
