import { type FormEvent, type ReactNode, useCallback, useEffect, useMemo, useState } from 'react';
import ReactDOM from 'react-dom/client';
import './style.css';

type Instrument = {
  id: number;
  symbol: string;
  display_name: string;
  base_currency: string;
  quote_currency: string;
  is_active: boolean;
};

type SignalRevision = {
  instrument_symbol: string;
  direction: 'buy' | 'sell';
  signal_type: 'market' | 'pending';
  entry_price: string;
  stop_loss: string;
  take_profit_targets: Array<{ position: number; price: string }>;
};

type Signal = {
  id: number;
  origin: 'human' | 'ai' | 'hybrid';
  status: string;
  created_at: string;
  current_revision: SignalRevision | null;
};

type Page<T> = { count: number; results: T[] };
type DashboardData = {
  instruments: Instrument[];
  instrumentCount: number;
  signals: Signal[];
  signalCount: number;
  publishedCount: number;
};

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '';

async function request<T>(path: string, token: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      Accept: 'application/json',
      ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
      Authorization: `Bearer ${token}`,
      ...init?.headers,
    },
  });
  if (response.status === 401) throw new Error('Your session has expired. Sign in again to refresh the dashboard.');
  if (response.status === 403) throw new Error('Your account does not have permission to view this information.');
  if (!response.ok) throw new Error(`The API returned ${response.status}. Please try again.`);
  return response.json() as Promise<T>;
}

function Icon({ name, size = 18 }: { name: string; size?: number }) {
  const paths: Record<string, ReactNode> = {
    overview: <><rect x="3" y="3" width="7" height="7" rx="1.4" /><rect x="14" y="3" width="7" height="4" rx="1.4" /><rect x="14" y="10" width="7" height="11" rx="1.4" /><rect x="3" y="13" width="7" height="8" rx="1.4" /></>,
    market: <><path d="M3 17.5 8.2 12l3.8 3.5L20.5 6" /><path d="M15 6h5.5v5.5" /></>,
    signal: <><path d="m4 16 5-5 3.5 3.5L20 7" /><path d="M15 7h5v5" /><path d="M4 4v16h16" /></>,
    search: <><circle cx="10.8" cy="10.8" r="6.8" /><path d="m16 16 4.5 4.5" /></>,
    bell: <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" /><path d="M10 21h4" /></>,
    chevron: <path d="m9 18 6-6-6-6" />,
    plus: <><path d="M12 5v14M5 12h14" /></>,
    arrow: <><path d="M7 17 17 7M7 7h10v10" /></>,
    shield: <><path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z" /><path d="m9 12 2 2 4-4" /></>,
    clock: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
    logout: <><path d="M10 17l5-5-5-5M15 12H3" /><path d="M12 3h6a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-6" /></>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name] ?? paths.overview}</svg>;
}

function App() {
  const [token, setToken] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [data, setData] = useState<DashboardData>({ instruments: [], instrumentCount: 0, signals: [], signalCount: 0, publishedCount: 0 });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [loginError, setLoginError] = useState('');

  const loadDashboard = useCallback(async (accessToken: string) => {
    setLoading(true);
    setError('');
    try {
      const [instrumentPage, signalPage, publishedPage] = await Promise.all([
        request<Page<Instrument>>('/api/v1/instruments/?active=true', accessToken),
        request<Page<Signal>>('/api/v1/signals/', accessToken),
        request<Page<Signal>>('/api/v1/signals/?status=published', accessToken),
      ]);
      setData({ instruments: instrumentPage.results, instrumentCount: instrumentPage.count, signals: signalPage.results, signalCount: signalPage.count, publishedCount: publishedPage.count });
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not load dashboard data.');
      if (reason instanceof Error && reason.message.startsWith('Your session')) setToken('');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (token) void loadDashboard(token);
  }, [token, loadDashboard]);

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoginError('');
    try {
      const response = await fetch(`${API_BASE}/api/v1/auth/token/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify({ username, password }),
      });
      if (!response.ok) {
        setLoginError(response.status === 401 ? 'Those sign-in details were not accepted.' : `The API returned ${response.status}.`);
        return;
      }
      const body = (await response.json()) as { access: string };
      setPassword('');
      setToken(body.access);
    } catch {
      setLoginError('The API could not be reached. Check that the backend is running.');
    }
  }

  const activeInstruments = useMemo(() => data.instruments.filter((item) => item.is_active), [data.instruments]);
  const recentSignals = data.signals.slice(0, 5);
  const todayLabel = new Intl.DateTimeFormat('en', { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' }).format(new Date()).toUpperCase();

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#overview" aria-label="Forex Intelligence home">
          <span className="brand-mark"><span /><span /><span /></span>
          <span className="brand-name">forex<span>intel</span></span>
        </a>
        <div className="workspace-label">WORKSPACE</div>
        <nav className="primary-nav" aria-label="Main navigation">
          <a className="nav-link active" href="#overview"><Icon name="overview" />Overview</a>
          <a className="nav-link" href="#markets"><Icon name="market" />Markets<span className="nav-soon">Soon</span></a>
          <a className="nav-link" href="#signals"><Icon name="signal" />Signals<span className="nav-count">{data.signals.length || '—'}</span></a>
        </nav>
        <div className="sidebar-bottom">
          <div className="data-status"><span className="status-dot muted" /><div><strong>Market feed</strong><small>Not connected</small></div><Icon name="chevron" size={15} /></div>
          <div className="account-row">
            <div className="avatar">{username ? username.slice(0, 1).toUpperCase() : 'FI'}</div>
            <div className="account-copy"><strong>{username || 'Guest workspace'}</strong><small>{token ? 'Signed in' : 'Sign in to load data'}</small></div>
            {token && <button className="icon-button logout" onClick={() => { setToken(''); setData({ instruments: [], instrumentCount: 0, signals: [], signalCount: 0, publishedCount: 0 }); }} aria-label="Sign out"><Icon name="logout" /></button>}
          </div>
        </div>
      </aside>

      <main className="main-area" id="overview">
        <header className="topbar">
          <div className="breadcrumb">Workspace <Icon name="chevron" size={14} /><strong>Overview</strong></div>
          <div className="topbar-right"><span className="market-state"><span className="status-dot muted" />Market feed unavailable</span><button className="icon-button notification" aria-label="Notifications"><Icon name="bell" /><i /></button></div>
        </header>

        <div className="content-wrap">
          <section className="welcome-row">
            <div><p className="eyebrow">{todayLabel} <span className="date-line" /></p><h1>Market overview</h1><p className="subtitle">A clear view of your instruments and signal activity.</p></div>
            <div className="welcome-actions"><button className="button button-secondary" onClick={() => token && void loadDashboard(token)} disabled={!token || loading}><Icon name="clock" size={16} />{loading ? 'Refreshing…' : 'Refresh'}</button><button className="button button-primary" onClick={() => document.getElementById('signals')?.scrollIntoView({ behavior: 'smooth' })}><Icon name="plus" size={17} />View signals</button></div>
          </section>

          {error && <div className="alert" role="alert"><span>{error}</span><button onClick={() => setError('')}>Dismiss</button></div>}

          {!token && <section className="connect-banner"><div className="connect-icon"><Icon name="shield" size={21} /></div><div className="connect-copy"><strong>Connect your workspace</strong><span>Sign in with your Forex Intelligence account to load your instruments and signals.</span></div><form className="inline-login" onSubmit={signIn}><input aria-label="Username" autoComplete="username" placeholder="Username" value={username} onChange={(event) => setUsername(event.target.value)} required /><input aria-label="Password" type="password" autoComplete="current-password" placeholder="Password" value={password} onChange={(event) => setPassword(event.target.value)} required /><button className="button button-primary" type="submit">Sign in <Icon name="arrow" size={15} /></button></form>{loginError && <span className="login-error" role="alert">{loginError}</span>}</section>}

          <section className="metric-grid" aria-label="Market summary">
            <article className="metric-card"><div className="metric-top"><span>Tracked pairs</span><span className="metric-icon green"><Icon name="market" /></span></div><div className="metric-value">{token ? data.instrumentCount : '—'}<small>{token ? 'active instruments' : 'sign in to view'}</small></div><div className="metric-foot"><span className="plain-status"><span className="status-dot muted" />Prices unavailable</span></div></article>
            <article className="metric-card"><div className="metric-top"><span>Published signals</span><span className="metric-icon blue"><Icon name="signal" /></span></div><div className="metric-value">{token ? data.publishedCount : '—'}<small>{token ? 'currently published' : 'sign in to view'}</small></div><div className="metric-foot"><span className="plain-status">Human review required for AI candidates</span></div></article>
            <article className="metric-card"><div className="metric-top"><span>Signal performance</span><span className="metric-icon purple"><Icon name="arrow" /></span></div><div className="metric-value pending">Not calculated</div><div className="metric-foot"><span className="plain-status">Verification data not connected</span></div></article>
            <article className="metric-card"><div className="metric-top"><span>Market status</span><span className="metric-icon amber"><Icon name="clock" /></span></div><div className="metric-value pending">No live feed</div><div className="metric-foot"><span className="plain-status"><span className="status-dot muted" />Provider setup required</span></div></article>
          </section>

          <section className="panel market-panel" id="markets">
            <div className="panel-heading"><div><h2>Market watch</h2><p>Your tracked instruments at a glance</p></div><button className="text-button" disabled>Open markets <Icon name="chevron" size={15} /></button></div>
            <div className="market-feed-note"><div className="feed-graphic"><span /><span /><span /><span /><span /><span /><span /></div><div className="feed-note-copy"><strong>Live prices will appear here</strong><span>A licensed market data connection is required before quotes can be displayed. No sample or simulated prices are shown.</span></div><span className="feed-tag"><i />Feed disconnected</span></div>
            <div className="watch-table-wrap"><table className="watch-table"><thead><tr><th>INSTRUMENT</th><th>MARKET PRICE</th><th>24H CHANGE</th><th>SESSION</th></tr></thead><tbody>{activeInstruments.length ? activeInstruments.slice(0, 5).map((item) => <tr key={item.id}><td><div className="pair-cell"><span className="pair-icon">{item.base_currency.slice(0, 1) || item.symbol.slice(0, 1)}</span><span><strong>{item.symbol}</strong><small>{item.display_name}</small></span></div></td><td className="unavailable">— <small>Awaiting feed</small></td><td className="unavailable">—</td><td><span className="session-pill">Unavailable</span></td></tr>) : <tr><td colSpan={4}><div className="empty-table">{token ? 'No active instruments have been configured yet.' : 'Sign in to view configured instruments.'}</div></td></tr>}</tbody></table></div>
          </section>

          <section className="panel signals-panel" id="signals">
            <div className="panel-heading"><div><h2>Recent signals</h2><p>Latest signal activity across your workspace</p></div><span className="panel-count">{token ? `${data.signals.length} total` : 'Sign in required'}</span></div>
            <div className="signal-table-wrap"><table className="signal-table"><thead><tr><th>INSTRUMENT</th><th>DIRECTION</th><th>ENTRY</th><th>STOP LOSS</th><th>ORIGIN</th><th>STATUS</th></tr></thead><tbody>{recentSignals.map((signal) => <tr key={signal.id}><td><strong>{signal.current_revision?.instrument_symbol ?? '—'}</strong><small className="row-sub">{signal.current_revision?.signal_type ?? 'Signal'}</small></td><td><span className={`direction ${signal.current_revision?.direction ?? ''}`}>{signal.current_revision?.direction === 'buy' ? '↗ BUY' : signal.current_revision?.direction === 'sell' ? '↘ SELL' : '—'}</span></td><td>{signal.current_revision?.entry_price ?? '—'}</td><td>{signal.current_revision?.stop_loss ?? '—'}</td><td><span className={`origin-tag ${signal.origin}`}>{signal.origin}</span></td><td><span className={`status-tag ${signal.status}`}>{signal.status.replace('_', ' ')}</span></td></tr>)}{!recentSignals.length && <tr><td colSpan={6}><div className="empty-table">{token ? 'No signals yet. Your approved and candidate signals will show here.' : 'Sign in to view recent signals.'}</div></td></tr>}</tbody></table></div>
            <div className="panel-footer"><span>AI candidates remain unpublished until human approval.</span><a href="#overview">Back to overview <Icon name="arrow" size={14} /></a></div>
          </section>

          <footer className="page-footer"><span>Forex Intelligence <b>·</b> Market data is not connected</span><span>Prices and performance appear only when supported by verified source data.</span></footer>
        </div>
      </main>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById('root')!).render(<App />);
