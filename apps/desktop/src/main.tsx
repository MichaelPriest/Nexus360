import React, { useState } from 'react';
import { createRoot } from 'react-dom/client';
import { invoke } from '@tauri-apps/api/core';
import './style.css';

type Device = {
  host: string; port: number; name: string; mode: string; pairing_available: boolean;
};
type Screen = 'connection' | 'about';
function App() {
  const [screen, setScreen] = useState<Screen>('connection');
  const [devices, setDevices] = useState<Device[]>([]);
  const [busy, setBusy] = useState(false);
  const [searched, setSearched] = useState(false);
  const [error, setError] = useState('');
  const [host, setHost] = useState('');
  const [port, setPort] = useState('47360');
  const [validated, setValidated] = useState('');
  const [validating, setValidating] = useState(false);

  async function discover() {
    setBusy(true); setError(''); setDevices([]); setSearched(false);
    try {
      setDevices(await invoke<Device[]>('discover_consoles'));
      setSearched(true);
    } catch (err) {
      setError(typeof err === 'string' ? err : 'Não foi possível executar a descoberta nativa.');
    } finally { setBusy(false); }
  }
  async function validate(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setValidated(''); setError('');
    if (!/^\d{1,5}$/.test(port) || Number(port) < 1 || Number(port) > 65535) {
      setError('Informe uma porta entre 1 e 65535.'); return;
    }
    setValidating(true);
    try {
      setValidated(await invoke<string>('validate_endpoint', {host, port: Number(port)}));
    } catch (err) {
      setError(typeof err === 'string' ? err : 'Falha ao validar o endereço.');
    } finally { setValidating(false); }
  }
  return (
    <div className="shell">
      <aside>
        <div className="brand"><span className="mark" aria-hidden="true">N</span><span>NEXUS<span className="accent">360</span><small>DESKTOP</small></span></div>
        <div className="nav-label">Dispositivo</div>
        <nav aria-label="Menu principal">
          <button className={screen === 'connection' ? 'active' : ''} onClick={()=>setScreen('connection')} aria-current={screen==='connection'?'page':undefined}><span aria-hidden="true">◉</span> Conexão</button>
          <button className={screen === 'about' ? 'active' : ''} onClick={()=>setScreen('about')} aria-current={screen==='about'?'page':undefined}><span aria-hidden="true">ⓘ</span> Sobre o projeto</button>
        </nav>
        <div className="aside-bottom">Nexus360 · Rede local<br/>Desktop 0.1.0 experimental</div>
      </aside>
      <main>
        <header><span>Central do Xbox 360</span><span className="status"><i/> Sem sessão</span></header>
        {screen === 'connection' ? <div className="content">
          <div className="heading"><div><h1>Conexão com o console</h1><p>Encontre dispositivos Nexus na sua rede local.</p></div><button className="primary" disabled={busy} onClick={discover}>{busy?'Buscando…':'Buscar na rede'}</button></div>
          <div className="notice"><strong>Prévia de descoberta LAN</strong><p>Os resultados são anúncios não autenticados. O pareamento TLS e o controle do Xbox ainda não estão disponíveis neste cliente Rust.</p></div>
          <section className="panel">
            <div className="panel-head"><h2>Dispositivos encontrados</h2><span className="count">{devices.length}</span></div>
            <div aria-live="polite">
              {busy ? <div className="empty">Buscando anúncios por até 2 segundos…</div> : devices.length === 0 ? <div className="empty"><span className="radar" aria-hidden="true">◎</span><strong>{searched?'Nenhum anúncio recebido':'Nenhum dispositivo selecionado'}</strong><p>{searched?'Verifique a rede local e se o serviço de laboratório está ativo.':'Inicie uma busca ou valide um endereço manualmente.'}</p></div> : devices.map(d=><div className="device" key={d.host+':'+d.port}><div className="device-mark" aria-hidden="true">▣</div><div className="device-text"><strong>{d.name}</strong><small>{d.host}:{d.port} · {d.mode}</small><span className="hint">{d.pairing_available?'Anuncia pareamento · não autenticado':'Diagnóstico ou pareamento indisponível'}</span></div><button disabled={d.port===0||validating} onClick={()=>{setHost(d.host);setPort(String(d.port));setValidated('');}}>Usar endereço</button></div>)}
            </div>
          </section>
          <section className="panel manual">
            <h2>Endereço manual</h2><p>Valida apenas o formato do endereço, sem realizar conexão.</p>
            <form onSubmit={validate}><label>IP do dispositivo<input required maxLength={64} value={host} placeholder="192.168.1.10" disabled={validating} onChange={e=>{setHost(e.target.value);setValidated('');}}/></label><label>Porta<input required inputMode="numeric" maxLength={5} value={port} disabled={validating} onChange={e=>{setPort(e.target.value);setValidated('');}}/></label><button disabled={validating}>{validating?'Validando…':'Validar endereço'}</button></form>
            {validated && <p className="result" role="status">Formato válido: {validated}. Nenhuma conexão foi realizada.</p>}
          </section>
          {error && <div className="error" role="alert">{error}</div>}
        </div> : <div className="content">
          <h1>Sobre o Nexus360</h1><p>Companion independente para Xbox 360 modificado.</p>
          <section className="panel about"><h2>Componentes</h2><dl><dt>Desktop</dt><dd>Rust · Tauri · React · descoberta LAN</dd><dt>Mobile</dt><dd>Flutter · Android e iOS como alvos</dd><dt>NexusConnect.xex</dt><dd>C/C++ · plugin residente ainda não validado</dd></dl><h2>Privacidade</h2><p>Sem conta, servidor remoto ou telemetria nesta prévia. Nenhuma credencial é solicitada ou persistida.</p></section>
        </div>}
      </main>
    </div>
  );
}
createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>);
