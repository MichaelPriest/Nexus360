#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use nexus_core::{DetectedConsole, session::{Session, StatusSummary}, inventory::{Inventory, Section}};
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

fn main() {
    tauri::Builder::default()
        .manage(DiscoveryGate::default())
        .manage(SessionState::default())
        .invoke_handler(tauri::generate_handler![discover_consoles, validate_endpoint, pair_console, refresh_status, disconnect_console, read_inventory])
        .run(tauri::generate_context!())
        .expect("Nexus360 desktop startup failed");
}
