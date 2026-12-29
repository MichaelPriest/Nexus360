#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use nexus_core::DetectedConsole;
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

fn main() {
    tauri::Builder::default()
        .manage(DiscoveryGate::default())
        .invoke_handler(tauri::generate_handler![discover_consoles, validate_endpoint])
        .run(tauri::generate_context!())
        .expect("Nexus360 desktop startup failed");
}
