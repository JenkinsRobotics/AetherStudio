import { useEffect, useState } from 'react';
import { Button, Checkbox } from '@aether/ui';
import './AgentConnections.css';

type Device = { id: string; user_id: string; username: string; name: string; created: string; last_seen: string | null; active: boolean };
async function call<T>(action: string, data = {}): Promise<T> {
  const response = await fetch(`/api/drive/${action}`, {
    method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'The sync devices could not be updated.');
  return result as T;
}
const when = (value: string | null) => value ? new Date(value).toLocaleString() : 'Never';
export function SyncDevices({ admin }: { admin: boolean }) {
  const [devices, setDevices] = useState<Device[] | null>(null);
  const [all, setAll] = useState(false), [confirming, setConfirming] = useState('');
  const [busy, setBusy] = useState(false), [error, setError] = useState(''), [notice, setNotice] = useState('');
  useEffect(() => {
    let active = true;
    setError('');
    void call<{ devices: Device[] }>('sync_devices', all ? { all: true } : {}).then(value => { if (active) setDevices(value.devices); }).catch(e => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [all]);
  async function revoke(id: string) {
    setBusy(true); setError(''); setNotice('');
    try {
      await call('sync_device_revoke', { id });
      setDevices(current => current && current.map(item => item.id === id ? { ...item, active: false } : item));
      setNotice('Sync device revoked.');
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); setConfirming(''); }
  }
  return <div className="agent-connections">
    {admin && <Checkbox label="All users" checked={all} onChange={event => setAll(event.target.checked)} />}
    {error && <p role="alert">{error}</p>}{notice && <p role="status">{notice}</p>}
    <div className="agent-connections__list" aria-label="Aether Drive sync devices">{devices?.map(item => <article key={item.id}>
      <div><strong>{item.name}</strong>{all && <p>{item.username}</p>}<p>Added {when(item.created)} · Last seen {when(item.last_seen)}</p><small>{item.active ? 'Active' : 'Revoked'}</small></div>
      {item.active && (confirming === item.id
        ? <span><Button disabled={busy} onClick={() => void revoke(item.id)}>Revoke?</Button><Button disabled={busy} onClick={() => setConfirming('')}>Keep</Button></span>
        : <Button disabled={busy} aria-label={`Revoke ${item.name}`} onClick={() => setConfirming(item.id)}>Revoke</Button>)}
    </article>)}{devices && !devices.length && <p>No sync devices yet.</p>}{!devices && !error && <p role="status">Loading sync devices…</p>}</div>
  </div>;
}
