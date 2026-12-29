// Only invoked by the simulator test harness; no real credentials or console.
use nexus_core::{session::Session, inventory::Section};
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
    let denied = std::env::var("NEXUS_TEST_DENIED").unwrap_or_default();
    for section in Section::ALL {
        if section.capability() == denied {
            assert!(!status.capabilities.contains(&section));
            assert!(session.inventory(section).is_err());
            continue;
        }
        assert!(status.capabilities.contains(&section));
        let list = session.inventory(section).expect("authenticated inventory");
        assert_eq!(list.section, section);
        if expected == "cpp-host" {
            assert_eq!(list.items.len(), 1);
            match section {
                Section::Library => assert_eq!(list.items[0].id.as_deref(), Some("ABCDEF01")),
                Section::Files => assert_eq!(list.items[0].size_bytes, Some(3)),
                Section::Downloads => {
                    assert_eq!(list.items[0].size_bytes, Some(3));
                    assert_eq!(list.items[0].sha256.as_deref(), Some("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"));
                }
                _ => ()
            }
        } else if section == Section::Library {
            assert_eq!(list.source, "simulator");
            assert_eq!(list.items[0].id.as_deref(), Some("demo"));
        }
    }
    session.logout().expect("logout");
    println!("Rust lab: wrong pin rejected; pinned pairing/status/inventory/logout passed");
}
