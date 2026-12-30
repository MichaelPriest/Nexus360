#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use nexus_core::{DetectedConsole, session::{Session, StatusSummary}, inventory::{Inventory, Section}, store_discovery::{DiscoveryPage, DiscoveryQuery}, transfer::{OfferSelection, Progress, Receipt}};
use nexus_core::activity::ActivityPage;
use nexus_core::player::PlayerSnapshot;
use nexus_core::companion::{MediaCommand, Snapshot};
use tauri::{Manager, ipc::Channel};
use std::sync::{Arc, Mutex};
use std::sync::atomic::{AtomicBool, Ordering};

#[derive(Default)]
struct DiscoveryGate(AtomicBool);
struct Reset<'a>(&'a AtomicBool);
impl Drop for Reset<'_> {
    fn drop(&mut self) {
        self.0.store(false, Ordering::Release);
    }
}

#[tauri::command]
async fn discover_consoles(gate: tauri::State<'_, DiscoveryGate>) -> Result<Vec<DetectedConsole>, String> {
    if gate.0.compare_exchange(false, true, Ordering::AcqRel, Ordering::Acquire).is_err() {
        return Err("Uma busca já está em andamento.".into());
    }
    let _reset = Reset(&gate.0);
    tauri::async_runtime::spawn_blocking(nexus_core::discover)
        .await
        .map_err(|_| "Falha na tarefa de descoberta.".to_string())?
        .map_err(|_| "Não foi possível buscar na rede local.".to_string())
}

#[tauri::command]
fn validate_endpoint(host: String, port: u16) -> Result<String, String> {
    nexus_core::endpoint(&host, port).map_err(str::to_string)
}

#[derive(Default)]
struct SessionState(Arc<Mutex<Option<Session>>>);

#[tauri::command]
async fn pair_console(state: tauri::State<'_, SessionState>, host: String, port: u16, fingerprint: String, code: String) -> Result<StatusSummary, String> {
    let state = Arc::clone(&state.0);
    tauri::async_runtime::spawn_blocking(move || {
        let mut slot = state.try_lock().map_err(|_| "Outra operação está em andamento.")?;
        if slot.is_some() { return Err("Desconecte a sessão atual primeiro.".into()); }
        let session = Session::pair(&host, port, &fingerprint, &code)?;
        match session.status() {
            Ok(status) => { *slot = Some(session); Ok(status) }
            Err(error) => { let _ = session.logout(); Err(error) }
        }
    }).await.map_err(|_| "Falha na tarefa de pareamento.".to_string())?
}

#[tauri::command]
async fn refresh_status(state: tauri::State<'_, SessionState>) -> Result<StatusSummary, String> {
    let state = Arc::clone(&state.0);
    tauri::async_runtime::spawn_blocking(move || {
        let mut slot = state.try_lock().map_err(|_| "Outra operação está em andamento.")?;
        let result = slot.as_ref().ok_or("Nenhuma sessão ativa.")?.status();
        if result.is_err() {
            if let Some(session) = slot.take() { let _ = session.logout(); }
        }
        result
    }).await.map_err(|_| "Falha na consulta de status.".to_string())?
}

#[tauri::command]
async fn disconnect_console(state: tauri::State<'_, SessionState>) -> Result<(), String> {
    let state = Arc::clone(&state.0);
    tauri::async_runtime::spawn_blocking(move || {
        let mut slot = state.try_lock().map_err(|_| "Outra operação está em andamento.")?;
        if let Some(session) = slot.take() {
            session.logout().map_err(|_| "Sessão local encerrada; não foi possível confirmar a revogação remota.".to_string())
        } else { Ok(()) }
    }).await.map_err(|_| "Falha ao encerrar a sessão.".to_string())?
}

#[tauri::command]
async fn read_inventory(state: tauri::State<'_, SessionState>, section: Section) -> Result<Inventory, String> {
    let state = Arc::clone(&state.0);
    tauri::async_runtime::spawn_blocking(move || {
        let slot = state.try_lock().map_err(|_| "Outra operação está em andamento.")?;
        slot.as_ref().ok_or("Nenhuma sessão ativa.")?.inventory(section)
    }).await.map_err(|_| "Falha na consulta do inventário.".to_string())?
}

#[tauri::command]
async fn read_store_discovery(state: tauri::State<'_, SessionState>, query: DiscoveryQuery) -> Result<DiscoveryPage, String> {
    let state = Arc::clone(&state.0);
    tauri::async_runtime::spawn_blocking(move || {
        let slot = state.lock().map_err(|_| "Sessão indisponível.")?;
        slot.as_ref().ok_or("Nenhuma sessão ativa.")?.store_discovery(&query)
    }).await.map_err(|_| "Falha na consulta da loja.".to_string())?
}

#[tauri::command]
async fn read_store_artwork(state: tauri::State<'_, SessionState>, provider:String, item:String) -> Result<Vec<u8>, String> {
    let state = Arc::clone(&state.0);
    tauri::async_runtime::spawn_blocking(move || {
        let slot = state.lock().map_err(|_| "Sessão indisponível.")?;
        slot.as_ref().ok_or("Nenhuma sessão ativa.")?.store_artwork(&provider,&item)
    }).await.map_err(|_| "Falha na consulta da capa.".to_string())?
}

#[tauri::command]
async fn read_player(state: tauri::State<'_, SessionState>) -> Result<PlayerSnapshot, String> {
    let state = Arc::clone(&state.0);
    tauri::async_runtime::spawn_blocking(move || {
        let slot = state.try_lock().map_err(|_| "Outra operação está em andamento.")?;
        slot.as_ref().ok_or("Nenhuma sessão ativa.")?.player()
    }).await.map_err(|_| "Falha na consulta do jogador.".to_string())?
}

#[tauri::command]
async fn read_activity(state: tauri::State<'_, SessionState>, after: u64) -> Result<ActivityPage, String> {
    let state = Arc::clone(&state.0);
    tauri::async_runtime::spawn_blocking(move || {
        let slot = state.try_lock().map_err(|_| "Outra operação está em andamento.")?;
        slot.as_ref().ok_or("Nenhuma sessão ativa.")?.activity(after)
    }).await.map_err(|_| "Falha na consulta de atividades.".to_string())?
}

#[tauri::command]
async fn read_companion(state: tauri::State<'_, SessionState>) -> Result<Snapshot, String> {
    let state = Arc::clone(&state.0);
    tauri::async_runtime::spawn_blocking(move || {
        let slot = state.try_lock().map_err(|_| "Outra operação está em andamento.")?;
        slot.as_ref().ok_or("Nenhuma sessão ativa.")?.companion()
    }).await.map_err(|_| "Falha na consulta da segunda tela.".to_string())?
}
#[tauri::command]
async fn companion_media(state: tauri::State<'_, SessionState>, command: MediaCommand) -> Result<Snapshot, String> {
    let state = Arc::clone(&state.0);
    tauri::async_runtime::spawn_blocking(move || {
        let slot = state.try_lock().map_err(|_| "Outra operação está em andamento.")?;
        slot.as_ref().ok_or("Nenhuma sessão ativa.")?.companion_media(command)
    }).await.map_err(|_| "Falha no comando de mídia.".to_string())?
}
#[tauri::command]
async fn companion_text(state: tauri::State<'_, SessionState>, text: String) -> Result<(), String> {
    let state = Arc::clone(&state.0);
    tauri::async_runtime::spawn_blocking(move || {
        let slot = state.try_lock().map_err(|_| "Outra operação está em andamento.")?;
        slot.as_ref().ok_or("Nenhuma sessão ativa.")?.companion_text(&text)
    }).await.map_err(|_| "Falha no teclado remoto.".to_string())?
}

#[derive(Default)]
struct TransferGate(Arc<Mutex<Option<Arc<AtomicBool>>>>);
struct TransferReset(Arc<Mutex<Option<Arc<AtomicBool>>>>);
impl Drop for TransferReset {
    fn drop(&mut self) {
        if let Ok(mut active)=self.0.lock() { *active=None; }
    }
}

#[tauri::command]
async fn download_offer(app: tauri::AppHandle, state: tauri::State<'_, SessionState>,
    gate: tauri::State<'_, TransferGate>, offer: OfferSelection, progress: Channel<Progress>) -> Result<Receipt,String> {
    let folder=app.path().app_local_data_dir().map_err(|_| "Pasta de dados local indisponível.")?.join("verified-downloads");
    let cancel=Arc::new(AtomicBool::new(false));
    {
        let mut active=gate.0.lock().map_err(|_| "Central de transferências indisponível.")?;
        if active.is_some() { return Err("Já existe uma transferência ativa.".into()); }
        *active=Some(Arc::clone(&cancel));
    }
    let reset=TransferReset(Arc::clone(&gate.0));
    let state=Arc::clone(&state.0);
    tauri::async_runtime::spawn_blocking(move || {
        let _reset=reset;
        let slot=state.try_lock().map_err(|_| "Outra operação está em andamento.")?;
        slot.as_ref().ok_or("Nenhuma sessão ativa.")?.download_offer(&offer,&folder,&cancel,|p| {
            progress.send(p).map_err(|_| "Canal de progresso encerrado.".to_string())
        })
    }).await.map_err(|_| "Falha na tarefa de download.".to_string())?
}
#[tauri::command]
fn community_omni_manifest() -> String {
    include_str!("../../../../release/omni360-discovery.json").to_owned()
}
#[tauri::command]
fn public_store_items() -> Result<Vec<nexus_core::direct_store::DirectItem>,String> {
    nexus_core::direct_store::items()
}
#[tauri::command]
async fn download_public_item(app: tauri::AppHandle, gate: tauri::State<'_, TransferGate>,
    id:String, progress:Channel<Progress>) -> Result<Receipt,String> {
    let folder=app.path().download_dir().map_err(|_| "Pasta Downloads indisponível.")?.join("Nexus360");
    let cancel=Arc::new(AtomicBool::new(false));
    {
        let mut active=gate.0.lock().map_err(|_| "Central de transferências indisponível.")?;
        if active.is_some() { return Err("Já existe uma transferência ativa.".into()); }
        *active=Some(Arc::clone(&cancel));
    }
    let reset=TransferReset(Arc::clone(&gate.0));
    tauri::async_runtime::spawn_blocking(move || {
        let _reset=reset;
        nexus_core::direct_store::download(&id,&folder,&cancel,|p|progress.send(p)
            .map_err(|_|"Canal de progresso encerrado.".to_string()))
    }).await.map_err(|_|"Falha na tarefa de download público.".to_string())?
}
#[tauri::command]
fn cancel_transfer(gate: tauri::State<'_, TransferGate>) -> Result<(),String> {
    let active=gate.0.lock().map_err(|_| "Central de transferências indisponível.")?;
    if let Some(flag)=active.as_ref() { flag.store(true,Ordering::Release); }
    Ok(())
}

fn main() {
    tauri::Builder::default()
        .manage(DiscoveryGate::default())
        .manage(SessionState::default())
        .manage(TransferGate::default())
        .invoke_handler(tauri::generate_handler![discover_consoles, validate_endpoint, pair_console, refresh_status, disconnect_console, read_inventory, read_store_discovery, read_store_artwork, read_player, read_activity, read_companion, companion_media, companion_text, download_offer, community_omni_manifest, public_store_items, download_public_item, cancel_transfer])
        .run(tauri::generate_context!())
        .expect("Nexus360 desktop startup failed");
}

