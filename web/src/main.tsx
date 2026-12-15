import { type FormEvent, type ReactNode, useCallback, useEffect, useMemo, useState } from 'react';
import ReactDOM from 'react-dom/client';
import {
  apiLogin,
  apiRequest,
  Instrument,
  InstrumentCategory,
  Page,
  patch,
  post,
  Signal,
  SignalEvent,
  SignalReview,
  SignalRevision,
} from './api';
import './style.css';

type Screen = 'overview' | 'instruments' | 'signals';
type DashboardData = { instruments: Instrument[]; signals: Signal[] };
type SignalTerms = {
  instrument: number;
  direction: 'buy' | 'sell';
  signal_type: 'market' | 'pending';
  entry_price: string;
  entry_range_min: string | null;
  entry_range_max: string | null;
  stop_loss: string;
  expires_at: string;
  take_profit_targets: string[];
};

function Icon({ name, size = 18 }: { name: string; size?: number }) {
  const paths: Record<string, ReactNode> = {
    overview: <><rect x="3" y="3" width="7" height="7" rx="1.4" /><rect x="14" y="3" width="7" height="4" rx="1.4" /><rect x="14" y="10" width="7" height="11" rx="1.4" /><rect x="3" y="13" width="7" height="8" rx="1.4" /></>,
    market: <><path d="M3 17.5 8.2 12l3.8 3.5L20.5 6" /><path d="M15 6h5.5v5.5" /></>,
    signal: <><path d="m4 16 5-5 3.5 3.5L20 7" /><path d="M15 7h5v5" /><path d="M4 4v16h16" /></>,
    chevron: <path d="m9 18 6-6-6-6" />,
    plus: <><path d="M12 5v14M5 12h14" /></>,
    arrow: <><path d="M7 17 17 7M7 7h10v10" /></>,
    shield: <><path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z" /><path d="m9 12 2 2 4-4" /></>,
    clock: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
    logout: <><path d="M10 17l5-5-5-5M15 12H3" /><path d="M12 3h6a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-6" /></>,
    close: <><path d="m18 6-12 12M6 6l12 12" /></>,
    back: <><path d="m15 18-6-6 6-6" /><path d="M9 12h12" /></>,
    edit: <><path d="m14 5 5 5M4 20l4.5-1 10-10a2.1 2.1 0 0 0-3-3l-10 10L4 20Z" /></>,
    dots: <><circle cx="5" cy="12" r="1" /><circle cx="12" cy="12" r="1" /><circle cx="19" cy="12" r="1" /></>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name] ?? paths.overview}</svg>;
}

function Modal({ title, onClose, children, wide = false }: { title: string; onClose: () => void; children: ReactNode; wide?: boolean }) {
  return <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
    <section className={`modal-card${wide ? ' modal-wide' : ''}`} role="dialog" aria-modal="true" aria-label={title}>
      <header className="modal-heading"><div><h2>{title}</h2><button type="button" className="icon-button" onClick={onClose} aria-label="Close"><Icon name="close" /></button></div></header>
      {children}
    </section>
  </div>;
}

function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return <label className="form-field"><span>{label}</span>{children}{hint && <small>{hint}</small>}</label>;
}

function toDateTimeLocal(value: string): string {
  const date = new Date(value);
  const localDate = new Date(date.getTime() - date.getTimezoneOffset() * 60_000);
  return localDate.toISOString().slice(0, 16);
}

function InstrumentEditor({
  instrument,
  categories,
  onClose,
  onSave,
}: {
  instrument: Instrument | null;
  categories: InstrumentCategory[];
  onClose: () => void;
  onSave: (payload: Record<string, unknown>) => Promise<void>;
}) {
  const [symbol, setSymbol] = useState(instrument?.symbol ?? '');
  const [displayName, setDisplayName] = useState(instrument?.display_name ?? '');
  const [category, setCategory] = useState(instrument?.category ?? categories[0]?.slug ?? '');
  const [base, setBase] = useState(instrument?.base_currency ?? '');
  const [quote, setQuote] = useState(instrument?.quote_currency ?? '');
  const [pipSize, setPipSize] = useState(instrument?.pip_size ?? '');
  const [precision, setPrecision] = useState(instrument ? String(instrument.price_precision) : '');
  const [active, setActive] = useState(instrument?.is_active ?? true);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState('');

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setFormError('');
    const payload = instrument
      ? { display_name: displayName.trim(), is_active: active }
      : {
          symbol: symbol.trim().toUpperCase(),
          display_name: displayName.trim(),
          category,
          base_currency: base.trim().toUpperCase(),
          quote_currency: quote.trim().toUpperCase(),
          pip_size: pipSize,
          price_precision: Number(precision),
          is_active: active,
        };
    try {
      await onSave(payload);
      onClose();
    } catch (reason) {
      setFormError(reason instanceof Error ? reason.message : 'Instrument could not be saved.');
    } finally {
      setBusy(false);
    }
  }

  return <Modal title={instrument ? `Edit ${instrument.symbol}` : 'Add instrument'} onClose={onClose}>
    <form className="form-body" onSubmit={submit}>
      <p className="form-intro">Instrument definitions control how prices are displayed and validated. Choose precision and pip size from your trusted instrument specification.</p>
      <div className="form-grid">
        <Field label="Symbol"><input value={symbol} onChange={(e) => setSymbol(e.target.value)} placeholder="EURUSD" required disabled={!!instrument} /></Field>
        <Field label="Display name"><input value={displayName} onChange={(e) => setDisplayName(e.target.value)} placeholder="Euro / US Dollar" required /></Field>
        {!instrument && <>
          <Field label="Category"><select value={category} onChange={(e) => setCategory(e.target.value)} required>{categories.map((item) => <option value={item.slug} key={item.slug}>{item.name}</option>)}</select></Field>
          <Field label="Base currency"><input value={base} onChange={(e) => setBase(e.target.value)} placeholder="EUR" maxLength={3} required /></Field>
          <Field label="Quote currency"><input value={quote} onChange={(e) => setQuote(e.target.value)} placeholder="USD" maxLength={3} required /></Field>
          <Field label="Pip size"><input inputMode="decimal" value={pipSize} onChange={(e) => setPipSize(e.target.value)} placeholder="0.0001" required /></Field>
          <Field label="Price precision"><input type="number" min="0" max="12" value={precision} onChange={(e) => setPrecision(e.target.value)} placeholder="5" required /></Field>
        </>}
      </div>
      {instrument && <div className="immutable-note">Pair identity and price precision are locked after a signal references this instrument. Create a replacement instrument if those values need correction.</div>}
      <label className="check-field"><input type="checkbox" checked={active} onChange={(e) => setActive(e.target.checked)} /><span>Instrument is active and available for new signals</span></label>
      {formError && <div className="form-error" role="alert">{formError}</div>}
      <div className="form-actions"><button type="button" className="button button-secondary" onClick={onClose} disabled={busy}>Cancel</button><button className="button button-primary" type="submit" disabled={busy}>{busy ? 'Saving…' : instrument ? 'Save changes' : 'Add instrument'}</button></div>
    </form>
  </Modal>;
}

function SignalEditor({
  signal,
  instruments,
  onClose,
  onSave,
}: {
  signal: Signal | null;
  instruments: Instrument[];
  onClose: () => void;
  onSave: (payload: SignalTerms, isRevision: boolean) => Promise<void>;
}) {
  const revision = signal?.current_revision;
  const initialInstrument = revision && instruments.some((item) => item.id === revision.instrument)
    ? revision.instrument
    : instruments[0]?.id;
  const [instrumentId, setInstrumentId] = useState(String(initialInstrument ?? ''));
  const [direction, setDirection] = useState<'buy' | 'sell'>(revision?.direction ?? 'buy');
  const [signalType, setSignalType] = useState<'market' | 'pending'>(revision?.signal_type ?? 'market');
  const [entry, setEntry] = useState(revision?.entry_price ?? '');
  const [rangeMin, setRangeMin] = useState(revision?.entry_range_min ?? '');
  const [rangeMax, setRangeMax] = useState(revision?.entry_range_max ?? '');
  const [stopLoss, setStopLoss] = useState(revision?.stop_loss ?? '');
  const [targets, setTargets] = useState<string[]>(revision?.take_profit_targets.map((target) => target.price) ?? ['']);
  const [expiresAt, setExpiresAt] = useState(revision ? toDateTimeLocal(revision.expires_at) : '');
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState('');
  const selectedInstrument = instruments.find((item) => item.id === Number(instrumentId));

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError('');
    setBusy(true);
    try {
      await onSave({
        instrument: Number(instrumentId),
        direction,
        signal_type: signalType,
        entry_price: entry,
        entry_range_min: rangeMin || null,
        entry_range_max: rangeMax || null,
        stop_loss: stopLoss,
        expires_at: new Date(expiresAt).toISOString(),
        take_profit_targets: targets.map((target) => target.trim()).filter(Boolean),
      }, !!signal);
      onClose();
    } catch (reason) {
      setFormError(reason instanceof Error ? reason.message : 'Signal could not be saved.');
    } finally {
      setBusy(false);
    }
  }

  return <Modal title={signal ? `Create revision for #${signal.id}` : 'Create human signal'} onClose={onClose} wide>
    <form className="form-body" onSubmit={submit}>
      {signal && <div className="immutable-note">This adds a new immutable revision and restarts review. Earlier terms and events stay in the audit history.</div>}
      <div className="form-grid">
        <Field label="Instrument"><select value={instrumentId} onChange={(e) => setInstrumentId(e.target.value)} required>{instruments.map((item) => <option value={item.id} key={item.id}>{item.symbol} · {item.display_name}</option>)}</select></Field>
        <Field label="Direction"><select value={direction} onChange={(e) => setDirection(e.target.value as 'buy' | 'sell')}><option value="buy">BUY</option><option value="sell">SELL</option></select></Field>
        <Field label="Signal type"><select value={signalType} onChange={(e) => setSignalType(e.target.value as 'market' | 'pending')}><option value="market">Market</option><option value="pending">Pending</option></select></Field>
        <Field label="Entry price" hint={selectedInstrument ? `Maximum ${selectedInstrument.price_precision} decimal places` : undefined}><input inputMode="decimal" value={entry} onChange={(e) => setEntry(e.target.value)} placeholder="Enter a price" required /></Field>
        <Field label="Entry range minimum" hint="Optional; provide both range values together"><input inputMode="decimal" value={rangeMin} onChange={(e) => setRangeMin(e.target.value)} placeholder="Optional" /></Field>
        <Field label="Entry range maximum"><input inputMode="decimal" value={rangeMax} onChange={(e) => setRangeMax(e.target.value)} placeholder="Optional" /></Field>
        <Field label="Stop loss"><input inputMode="decimal" value={stopLoss} onChange={(e) => setStopLoss(e.target.value)} placeholder="Enter a price" required /></Field>
        <Field label="Expiry"><input type="datetime-local" value={expiresAt} onChange={(e) => setExpiresAt(e.target.value)} required /></Field>
      </div>
      <div className="target-editor"><div className="target-heading"><div><strong>Take profit targets</strong><small>Enter targets nearest to farthest. Prices are sent as decimal strings.</small></div><button className="button button-secondary button-small" type="button" onClick={() => setTargets((current) => [...current, ''])}><Icon name="plus" size={14} />Add target</button></div>
        <div className="target-list">{targets.map((target, index) => <div className="target-input" key={index}><span>TP {index + 1}</span><input inputMode="decimal" value={target} onChange={(e) => setTargets((current) => current.map((item, itemIndex) => itemIndex === index ? e.target.value : item))} placeholder="Target price" required /><button type="button" className="icon-button" onClick={() => setTargets((current) => current.length > 1 ? current.filter((_, itemIndex) => itemIndex !== index) : current)} aria-label={`Remove target ${index + 1}`} disabled={targets.length === 1}><Icon name="close" size={15} /></button></div>)}</div>
      </div>
      <div className="form-note">The server validates direction, price precision, entry ranges, stop loss, targets, and expiry. Prices must come from your own analysis; this app does not supply market quotes.</div>
      {formError && <div className="form-error" role="alert">{formError}</div>}
      <div className="form-actions"><button type="button" className="button button-secondary" onClick={onClose} disabled={busy}>Cancel</button><button className="button button-primary" type="submit" disabled={busy || !instrumentId}>{busy ? 'Saving…' : signal ? 'Save new revision' : 'Create draft'}</button></div>
    </form>
  </Modal>;
}

function ReasonDialog({ title, onClose, onSubmit }: { title: string; onClose: () => void; onSubmit: (reason: string) => Promise<void> }) {
  const [reason, setReason] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError('');
    try { await onSubmit(reason.trim()); onClose(); }
    catch (problem) { setError(problem instanceof Error ? problem.message : 'Action failed.'); }
    finally { setBusy(false); }
  }
  return <Modal title={title} onClose={onClose}><form className="form-body" onSubmit={submit}><Field label="Reason"><textarea rows={4} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Record why this action was taken" required /></Field>{error && <div className="form-error">{error}</div>}<div className="form-actions"><button type="button" className="button button-secondary" onClick={onClose} disabled={busy}>Cancel</button><button className="button button-primary" disabled={busy || !reason.trim()}>{busy ? 'Saving…' : 'Confirm'}</button></div></form></Modal>;
}

function SignalDetails({
  signal,
  events,
  reviews,
  revisions,
  onClose,
  onAction,
  onRevise,
}: {
  signal: Signal;
  events: SignalEvent[];
  reviews: SignalReview[];
  revisions: SignalRevision[];
  onClose: () => void;
  onAction: (action: string) => void;
  onRevise: () => void;
}) {
  const current = signal.current_revision;
  const canCancel = ['draft', 'candidate', 'pending_review', 'approved', 'published'].includes(signal.status);
  return <Modal title={`Signal #${signal.id}`} onClose={onClose} wide>
    <div className="detail-content">
      <div className="detail-summary"><div><span className={`direction ${current?.direction ?? ''}`}>{current?.direction?.toUpperCase() ?? 'Signal'}</span><h3>{current?.instrument_symbol ?? 'Terms unavailable'}</h3><span className={`status-tag ${signal.status}`}>{signal.status.replace('_', ' ')}</span></div><span className={`origin-tag ${signal.origin}`}>{signal.origin} origin</span></div>
      {current && <div className="term-grid"><div><small>ENTRY</small><strong>{current.entry_price}</strong></div><div><small>STOP LOSS</small><strong>{current.stop_loss}</strong></div><div><small>EXPIRY</small><strong>{new Date(current.expires_at).toLocaleString()}</strong></div><div><small>REVISION</small><strong>#{current.revision_number}</strong></div></div>}
      {current && <div className="detail-targets"><strong>Take profit targets</strong><div>{current.take_profit_targets.map((target) => <span key={target.position}>TP{target.position}<b>{target.price}</b></span>)}</div></div>}
      <div className="detail-actions">
        {['draft', 'candidate'].includes(signal.status) && <button className="button button-secondary" onClick={() => onAction('submit')}>Submit for review</button>}
        {signal.status === 'pending_review' && <><button className="button button-secondary" onClick={() => onAction('reject')}>Reject</button><button className="button button-primary" onClick={() => onAction('approve')}>Approve</button></>}
        {signal.status === 'approved' && <button className="button button-primary" onClick={() => onAction('publish')}>Publish signal</button>}
        {canCancel && <button className="button button-danger" onClick={() => onAction('cancel')}>Cancel signal</button>}
        {canCancel && <button className="button button-secondary" onClick={onRevise}><Icon name="edit" size={15} />New revision</button>}
      </div>
      <div className="history-grid">
        <section className="history-section"><h3>Lifecycle events</h3>{events.length ? <ol className="timeline">{events.map((event) => <li key={event.id}><span className="timeline-dot" /><div><strong>{event.event_type.replace(/_/g, ' ')}</strong><small>{event.from_status ? `${event.from_status.replace(/_/g, ' ')} → ` : ''}{event.to_status.replace(/_/g, ' ')}</small><small>{new Date(event.created_at).toLocaleString()}</small>{event.reason && <p>{event.reason}</p>}</div></li>)}</ol> : <p className="history-empty">No lifecycle events.</p>}</section>
        <section className="history-section"><h3>Review record</h3>{reviews.length ? reviews.map((review) => <div className="review-item" key={review.id}><strong>{review.decision}</strong><small>{new Date(review.created_at).toLocaleString()}</small>{review.reason && <p>{review.reason}</p>}</div>) : <p className="history-empty">No review has been recorded.</p>}<h3 className="revision-heading">Revisions</h3>{revisions.length ? revisions.map((item) => <div className="revision-item" key={item.id}><span>Revision {item.revision_number}</span><small>{item.instrument_symbol} · {item.direction.toUpperCase()} · {new Date(item.created_at).toLocaleString()}</small></div>) : <p className="history-empty">No revision history.</p>}</section>
      </div>
    </div>
  </Modal>;
}

function App() {
  const [token, setToken] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [data, setData] = useState<DashboardData>({ instruments: [], signals: [] });
  const [categories, setCategories] = useState<InstrumentCategory[]>([]);
  const [screen, setScreen] = useState<Screen>('overview');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [loginError, setLoginError] = useState('');
  const [instrumentEditor, setInstrumentEditor] = useState<Instrument | null | undefined>(undefined);
  const [signalEditor, setSignalEditor] = useState<Signal | null | undefined>(undefined);
  const [detailSignal, setDetailSignal] = useState<Signal | null>(null);
  const [events, setEvents] = useState<SignalEvent[]>([]);
  const [reviews, setReviews] = useState<SignalReview[]>([]);
  const [revisions, setRevisions] = useState<SignalRevision[]>([]);
  const [reasonAction, setReasonAction] = useState<{ signalId: number; action: 'reject' | 'cancel' } | null>(null);
  const [signalFilter, setSignalFilter] = useState('all');
  const [signalDirectionFilter, setSignalDirectionFilter] = useState('all');
  const [signalOriginFilter, setSignalOriginFilter] = useState('all');
  const [signalInstrumentFilter, setSignalInstrumentFilter] = useState('all');
  const [instrumentFilter, setInstrumentFilter] = useState('all');

  const loadData = useCallback(async (accessToken: string) => {
    setLoading(true);
    setError('');
    try {
      const [instrumentPage, signalPage] = await Promise.all([
        apiRequest<Page<Instrument>>('/api/v1/instruments/', accessToken),
        apiRequest<Page<Signal>>('/api/v1/signals/', accessToken),
      ]);
      setData({ instruments: instrumentPage.results, signals: signalPage.results });
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : 'Could not load workspace data.');
      if (problem instanceof Error && problem.message.startsWith('Your session')) setToken('');
    } finally { setLoading(false); }
  }, []);

  useEffect(() => { if (token) void loadData(token); }, [token, loadData]);

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoginError('');
    try {
      const result = await apiLogin(username, password);
      setPassword('');
      setToken(result.access);
    } catch (problem) { setLoginError(problem instanceof Error ? problem.message : 'Could not sign in.'); }
  }

  async function openInstruments() {
    setScreen('instruments');
    if (!token) return;
    setLoading(true);
    setError('');
    try {
      const page = await apiRequest<Page<Instrument>>('/api/v1/instruments/', token);
      setData((current) => ({ ...current, instruments: page.results }));
    } catch (problem) { setError(problem instanceof Error ? problem.message : 'Could not load instruments.'); }
    finally { setLoading(false); }
  }

  async function openSignalList() {
    setScreen('signals');
    if (token) await loadData(token);
  }

  async function startInstrumentEditor(instrument?: Instrument) {
    setError('');
    if (!instrument) {
      try {
        const page = await apiRequest<Page<InstrumentCategory>>('/api/v1/instrument-categories/', token);
        setCategories(page.results);
      } catch (problem) {
        setError(problem instanceof Error ? problem.message : 'Could not load instrument categories.');
        return;
      }
    }
    setInstrumentEditor(instrument ?? null);
  }

  async function saveInstrument(payload: Record<string, unknown>) {
    if (instrumentEditor) await patch(`/api/v1/instruments/${instrumentEditor.id}/`, token, payload);
    else await post('/api/v1/instruments/', token, payload);
    await loadData(token);
  }

  async function saveSignal(payload: SignalTerms, isRevision: boolean) {
    if (isRevision && signalEditor) await post(`/api/v1/signals/${signalEditor.id}/revisions/`, token, payload);
    else await post('/api/v1/signals/', token, { ...payload, origin: 'human' });
    await loadData(token);
  }

  async function openSignalDetails(signal: Signal) {
    setError('');
    setLoading(true);
    try {
      const [eventPage, reviewPage, revisionPage] = await Promise.all([
        apiRequest<Page<SignalEvent>>(`/api/v1/signals/${signal.id}/events/`, token),
        apiRequest<Page<SignalReview>>(`/api/v1/signals/${signal.id}/reviews/`, token),
        apiRequest<Page<SignalRevision>>(`/api/v1/signals/${signal.id}/revisions/`, token),
      ]);
      setEvents(eventPage.results);
      setReviews(reviewPage.results);
      setRevisions(revisionPage.results);
      setDetailSignal(signal);
    } catch (problem) { setError(problem instanceof Error ? problem.message : 'Could not load signal history.'); }
    finally { setLoading(false); }
  }

  async function runSignalAction(signalId: number, action: string, reason = '') {
    const needsBody = ['approve', 'reject', 'cancel', 'publish'].includes(action);
    await post(`/api/v1/signals/${signalId}/${action}/`, token, needsBody ? { reason } : {});
    setReasonAction(null);
    await loadData(token);
    if (detailSignal?.id === signalId) {
      const updated = data.signals.find((item) => item.id === signalId);
      const refreshed = await apiRequest<Signal>(`/api/v1/signals/${signalId}/`, token).catch(() => updated ?? null);
      if (refreshed) await openSignalDetails(refreshed);
    }
  }

  const activeInstruments = useMemo(() => data.instruments.filter((item) => item.is_active), [data.instruments]);
  const filteredInstruments = data.instruments.filter((item) => instrumentFilter === 'all' || (instrumentFilter === 'active' ? item.is_active : !item.is_active));
  const filteredSignals = data.signals.filter((item) =>
    (signalFilter === 'all' || item.status === signalFilter)
    && (signalDirectionFilter === 'all' || item.current_revision?.direction === signalDirectionFilter)
    && (signalOriginFilter === 'all' || item.origin === signalOriginFilter)
    && (signalInstrumentFilter === 'all' || item.current_revision?.instrument_symbol === signalInstrumentFilter),
  );
  const todayLabel = new Intl.DateTimeFormat('en', { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' }).format(new Date()).toUpperCase();
  const publishedCount = data.signals.filter((item) => item.status === 'published').length;

  return <div className="app-shell">
    <aside className="sidebar">
      <a className="brand" href="#overview" onClick={(e) => { e.preventDefault(); setScreen('overview'); }} aria-label="Forex Intelligence home"><span className="brand-mark"><span /><span /><span /></span><span className="brand-name">forex<span>intel</span></span></a>
      <div className="workspace-label">WORKSPACE</div>
      <nav className="primary-nav" aria-label="Main navigation">
        <button className={`nav-link${screen === 'overview' ? ' active' : ''}`} onClick={() => setScreen('overview')}><Icon name="overview" />Overview</button>
        <button className={`nav-link${screen === 'instruments' ? ' active' : ''}`} onClick={() => void openInstruments()}><Icon name="market" />Instruments<span className="nav-count">{token ? activeInstruments.length : '—'}</span></button>
        <button className={`nav-link${screen === 'signals' ? ' active' : ''}`} onClick={() => void openSignalList()}><Icon name="signal" />Signals<span className="nav-count">{token ? data.signals.length : '—'}</span></button>
      </nav>
      <div className="sidebar-bottom"><div className="data-status"><span className="status-dot muted" /><div><strong>Market feed</strong><small>Not connected</small></div><Icon name="chevron" size={15} /></div><div className="account-row"><div className="avatar">{username ? username.slice(0, 1).toUpperCase() : 'FI'}</div><div className="account-copy"><strong>{username || 'Guest workspace'}</strong><small>{token ? 'Signed in' : 'Sign in to load data'}</small></div>{token && <button className="icon-button logout" onClick={() => { setToken(''); setData({ instruments: [], signals: [] }); setScreen('overview'); }} aria-label="Sign out"><Icon name="logout" /></button>}</div></div>
    </aside>

    <main className="main-area" id="overview">
      <header className="topbar"><div className="breadcrumb">Workspace <Icon name="chevron" size={14} /><strong>{screen === 'overview' ? 'Overview' : screen === 'signals' ? 'Signals' : 'Instruments'}</strong></div><div className="topbar-right"><span className="market-state"><span className="status-dot muted" />Market feed unavailable</span></div></header>
      <div className="content-wrap">
        {error && <div className="alert" role="alert"><span>{error}</span><button onClick={() => setError('')}>Dismiss</button></div>}
        {!token && <section className="connect-banner"><div className="connect-icon"><Icon name="shield" size={21} /></div><div className="connect-copy"><strong>Connect your workspace</strong><span>Sign in to manage instruments and signals with your assigned permissions.</span></div><form className="inline-login" onSubmit={signIn}><input aria-label="Username" autoComplete="username" placeholder="Username" value={username} onChange={(e) => setUsername(e.target.value)} required /><input aria-label="Password" type="password" autoComplete="current-password" placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} required /><button className="button button-primary" type="submit">Sign in <Icon name="arrow" size={15} /></button></form>{loginError && <span className="login-error" role="alert">{loginError}</span>}</section>}

        {screen === 'overview' && <>
          <section className="welcome-row"><div><p className="eyebrow">{todayLabel} <span className="date-line" /></p><h1>Market overview</h1><p className="subtitle">Manage your instruments and signal activity.</p></div><div className="welcome-actions"><button className="button button-secondary" onClick={() => token && void loadData(token)} disabled={!token || loading}><Icon name="clock" size={16} />{loading ? 'Refreshing…' : 'Refresh'}</button><button className="button button-primary" onClick={() => void openSignalList()} disabled={!token}><Icon name="plus" size={17} />Manage signals</button></div></section>
          <section className="metric-grid" aria-label="Workspace summary"><article className="metric-card"><div className="metric-top"><span>Active instruments</span><span className="metric-icon green"><Icon name="market" /></span></div><div className="metric-value">{token ? activeInstruments.length : '—'}<small>{token ? 'configured pairs' : 'sign in to view'}</small></div><div className="metric-foot"><span className="plain-status"><span className="status-dot muted" />Prices unavailable</span></div></article><article className="metric-card"><div className="metric-top"><span>Published signals</span><span className="metric-icon blue"><Icon name="signal" /></span></div><div className="metric-value">{token ? publishedCount : '—'}<small>{token ? 'in current page' : 'sign in to view'}</small></div><div className="metric-foot"><span className="plain-status">AI candidates require human review</span></div></article><article className="metric-card"><div className="metric-top"><span>Signal performance</span><span className="metric-icon purple"><Icon name="arrow" /></span></div><div className="metric-value pending">Not calculated</div><div className="metric-foot"><span className="plain-status">Verification data not connected</span></div></article><article className="metric-card"><div className="metric-top"><span>Market status</span><span className="metric-icon amber"><Icon name="clock" /></span></div><div className="metric-value pending">No live feed</div><div className="metric-foot"><span className="plain-status"><span className="status-dot muted" />Provider setup required</span></div></article></section>
          <section className="panel market-panel"><div className="panel-heading"><div><h2>Instrument watchlist</h2><p>Configured pairs, without simulated prices</p></div><button className="text-button" onClick={() => void openInstruments()}>Manage instruments <Icon name="chevron" size={15} /></button></div><div className="market-feed-note"><div className="feed-graphic"><span /><span /><span /><span /><span /><span /><span /></div><div className="feed-note-copy"><strong>Live prices are not connected</strong><span>A licensed market data connection is required before quotes can be displayed.</span></div><span className="feed-tag"><i />Feed disconnected</span></div><div className="watch-table-wrap"><table className="watch-table"><thead><tr><th>INSTRUMENT</th><th>MARKET PRICE</th><th>FEED STATUS</th></tr></thead><tbody>{activeInstruments.slice(0, 5).map((item) => <tr key={item.id}><td><div className="pair-cell"><span className="pair-icon">{item.base_currency.slice(0, 1) || item.symbol.slice(0, 1)}</span><span><strong>{item.symbol}</strong><small>{item.display_name}</small></span></div></td><td className="unavailable">— <small>Awaiting feed</small></td><td><span className="session-pill">Unavailable</span></td></tr>)}{!activeInstruments.length && <tr><td colSpan={3}><div className="empty-table">{token ? 'No active instruments configured. Add your first instrument.' : 'Sign in to view and manage instruments.'}</div></td></tr>}</tbody></table></div></section>
          <SignalsTable signals={data.signals.slice(0, 5)} onOpen={openSignalDetails} title="Recent signals" subtitle="Open a signal to review its lifecycle and history" />
        </>}

        {screen === 'instruments' && <>
          <section className="welcome-row"><div><p className="eyebrow">WORKSPACE SETTINGS <span className="date-line" /></p><h1>Instruments</h1><p className="subtitle">Manage pair definitions used by signals and price validation.</p></div><div className="welcome-actions"><button className="button button-secondary" onClick={() => token && void openInstruments()} disabled={!token || loading}>Refresh</button><button className="button button-primary" onClick={() => void startInstrumentEditor()} disabled={!token}><Icon name="plus" size={16} />Add instrument</button></div></section>
          <section className="panel management-panel"><div className="panel-heading"><div><h2>Instrument definitions</h2><p>{data.instruments.length} loaded · no instrument can be hard deleted</p></div><select className="filter-select" value={instrumentFilter} onChange={(e) => setInstrumentFilter(e.target.value)}><option value="all">All instruments</option><option value="active">Active</option><option value="inactive">Inactive</option></select></div><div className="table-scroll"><table className="management-table"><thead><tr><th>PAIR</th><th>CATEGORY</th><th>PIP SIZE</th><th>PRECISION</th><th>STATUS</th><th></th></tr></thead><tbody>{filteredInstruments.map((item) => <tr key={item.id}><td><strong>{item.symbol}</strong><small>{item.display_name}</small></td><td>{item.category}</td><td>{item.pip_size}</td><td>{item.price_precision} decimal places</td><td><span className={`status-tag ${item.is_active ? 'published' : ''}`}>{item.is_active ? 'active' : 'inactive'}</span></td><td><button className="button button-secondary button-small" onClick={() => void startInstrumentEditor(item)}><Icon name="edit" size={14} />Edit</button></td></tr>)}{!filteredInstruments.length && <tr><td colSpan={6}><div className="empty-state"><span className="empty-icon"><Icon name="market" size={22} /></span><strong>{loading ? 'Loading instruments…' : 'No instruments found'}</strong><small>{instrumentFilter === 'inactive' ? 'No inactive instruments match this filter.' : 'Add a pair definition to use it in a signal.'}</small>{instrumentFilter !== 'inactive' && <button className="button button-primary" onClick={() => void startInstrumentEditor()} disabled={!token}><Icon name="plus" size={15} />Add first instrument</button>}</div></td></tr>}</tbody></table></div></section>
          <div className="info-strip"><Icon name="shield" size={17} /><span>After a signal references an instrument, its symbol, category, currencies, pip size, and precision are locked to preserve historical meaning. You can still change its display name or deactivate it.</span></div>
        </>}

        {screen === 'signals' && <>
          <section className="welcome-row"><div><p className="eyebrow">SIGNAL WORKSPACE <span className="date-line" /></p><h1>Signals</h1><p className="subtitle">Create terms, move drafts through review, and inspect the audit history.</p></div><div className="welcome-actions"><button className="button button-secondary" onClick={() => token && void loadData(token)} disabled={!token || loading}>Refresh</button><button className="button button-primary" onClick={() => setSignalEditor(null)} disabled={!token || !activeInstruments.length}><Icon name="plus" size={16} />Create human signal</button></div></section>
          <section className="panel management-panel"><div className="panel-heading"><div><h2>Signal lifecycle</h2><p>AI and hybrid items remain candidates until a human submits, reviews, and publishes them.</p></div><div className="filter-group"><select aria-label="Filter by status" className="filter-select" value={signalFilter} onChange={(e) => setSignalFilter(e.target.value)}><option value="all">All statuses</option>{['draft', 'candidate', 'pending_review', 'approved', 'published', 'rejected', 'cancelled', 'expired'].map((status) => <option value={status} key={status}>{status.replace('_', ' ')}</option>)}</select><select aria-label="Filter by instrument" className="filter-select" value={signalInstrumentFilter} onChange={(e) => setSignalInstrumentFilter(e.target.value)}><option value="all">All instruments</option>{data.instruments.map((item) => <option value={item.symbol} key={item.id}>{item.symbol}</option>)}</select><select aria-label="Filter by direction" className="filter-select" value={signalDirectionFilter} onChange={(e) => setSignalDirectionFilter(e.target.value)}><option value="all">All directions</option><option value="buy">BUY</option><option value="sell">SELL</option></select><select aria-label="Filter by origin" className="filter-select" value={signalOriginFilter} onChange={(e) => setSignalOriginFilter(e.target.value)}><option value="all">All origins</option><option value="human">Human</option><option value="ai">AI</option><option value="hybrid">Hybrid</option></select></div></div><SignalsTable signals={filteredSignals} onOpen={openSignalDetails} title="All signals" subtitle="Select a signal to see permitted lifecycle actions and history" /></section>
          <div className="info-strip"><Icon name="shield" size={17} /><span>Prices are entered as decimal text and validated by the backend. This workspace does not supply quotes or decide whether a signal was profitable.</span></div>
        </>}

        {loading && <div className="loading-indicator" role="status">Loading workspace…</div>}
        <footer className="page-footer"><span>Forex Intelligence <b>·</b> Independent trading workspace</span><span>Market data and verification are not connected.</span></footer>
      </div>
    </main>

    {instrumentEditor !== undefined && <InstrumentEditor instrument={instrumentEditor} categories={categories} onClose={() => setInstrumentEditor(undefined)} onSave={saveInstrument} />}
    {signalEditor !== undefined && <SignalEditor signal={signalEditor} instruments={activeInstruments} onClose={() => setSignalEditor(undefined)} onSave={saveSignal} />}
    {detailSignal && <SignalDetails signal={detailSignal} events={events} reviews={reviews} revisions={revisions} onClose={() => setDetailSignal(null)} onAction={(action) => {
      if (action === 'reject' || action === 'cancel') setReasonAction({ signalId: detailSignal.id, action });
      else void runSignalAction(detailSignal.id, action).catch((problem) => setError(problem instanceof Error ? problem.message : 'Signal action failed.'));
    }} onRevise={() => { setSignalEditor(detailSignal); setDetailSignal(null); }} />}
    {reasonAction && <ReasonDialog title={reasonAction.action === 'reject' ? 'Reject signal' : 'Cancel signal'} onClose={() => setReasonAction(null)} onSubmit={(reason) => runSignalAction(reasonAction.signalId, reasonAction.action, reason)} />}
  </div>;
}

function SignalsTable({ signals, onOpen, title, subtitle }: { signals: Signal[]; onOpen: (signal: Signal) => void; title: string; subtitle: string }) {
  return <section className="panel signals-panel"><div className="panel-heading"><div><h2>{title}</h2><p>{subtitle}</p></div></div><div className="signal-table-wrap"><table className="signal-table"><thead><tr><th>INSTRUMENT</th><th>DIRECTION</th><th>ENTRY</th><th>ORIGIN</th><th>STATUS</th><th></th></tr></thead><tbody>{signals.map((signal) => <tr key={signal.id} onClick={() => onOpen(signal)} className="clickable-row"><td><strong>{signal.current_revision?.instrument_symbol ?? '—'}</strong><small className="row-sub">Signal #{signal.id} · {signal.current_revision?.signal_type ?? 'terms unavailable'}</small></td><td><span className={`direction ${signal.current_revision?.direction ?? ''}`}>{signal.current_revision?.direction === 'buy' ? '↗ BUY' : signal.current_revision?.direction === 'sell' ? '↘ SELL' : '—'}</span></td><td>{signal.current_revision?.entry_price ?? '—'}</td><td><span className={`origin-tag ${signal.origin}`}>{signal.origin}</span></td><td><span className={`status-tag ${signal.status}`}>{signal.status.replace('_', ' ')}</span></td><td><button className="icon-button" aria-label={`Open signal ${signal.id}`} onClick={(event) => { event.stopPropagation(); onOpen(signal); }}><Icon name="chevron" size={16} /></button></td></tr>)}{!signals.length && <tr><td colSpan={6}><div className="empty-table">No signals match this view yet.</div></td></tr>}</tbody></table></div></section>;
}

ReactDOM.createRoot(document.getElementById('root')!).render(<App />);
