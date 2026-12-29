// Only invoked by the simulator test harness; no real credentials or console.
use nexus_core::session::Session;
fn main() {
    let port = std::env::var("NEXUS_TEST_PORT").unwrap().parse().unwrap();
    let pin = std::env::var("NEXUS_TEST_PIN").unwrap();
    let code = std::env::var("NEXUS_TEST_CODE").unwrap();
    let wrong = if pin == "00".repeat(32) { "11".repeat(32) } else { "00".repeat(32) };
    assert!(Session::pair("127.0.0.1", port, &wrong, &code).is_err());
    let session = Session::pair("127.0.0.1", port, &pin, &code).expect("pinned pair");
    let status = session.status().expect("status");
    let expected = std::env::var("NEXUS_TEST_MODE").unwrap_or_else(|_| "simulator".into());
    assert_eq!(status.mode, expected);
    if expected == "simulator" { assert_eq!(status.dashboard.as_deref(), Some("Simulador")); }
    session.logout().expect("logout");
    println!("Rust lab: wrong pin rejected; pinned pairing/status/logout passed");
}
