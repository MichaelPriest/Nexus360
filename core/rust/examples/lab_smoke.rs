// Only invoked by the simulator test harness; no real credentials or console.
use nexus_core::{session::Session, inventory::Section, store_discovery::DiscoveryQuery, transfer::OfferSelection};
use nexus_core::companion::{MediaCommand, Playback};
use sha2::{Digest,Sha256};
use std::sync::atomic::{AtomicBool,Ordering};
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
                    let payload:Vec<u8>=(0..=255).cycle().take(640000).collect();
                    let digest=format!("{:x}",Sha256::digest(&payload));
                    assert_eq!(list.items[0].size_bytes, Some(payload.len() as u64));
                    assert_eq!(list.items[0].sha256.as_deref(), Some(digest.as_str()));
                    let offer=OfferSelection{id:1,name:list.items[0].name.clone(),size_bytes:payload.len() as u64,sha256:digest};
                    let folder=tempfile::tempdir().unwrap();
                    let flag=AtomicBool::new(false);
                    let mut changed=offer.clone();changed.name="changed.bin".into();
                    assert!(session.download_offer(&changed,folder.path(),&flag,|_|Ok(())).is_err());
                    assert!(session.download_offer(&offer,folder.path(),&flag,|p|{
                        if p.received>0 {flag.store(true,Ordering::Release);}
                        Ok(())
                    }).is_err());
                    assert_eq!(std::fs::read_dir(folder.path()).unwrap().count(),0);
                    flag.store(false,Ordering::Release);
                    let receipt=session.download_offer(&offer,folder.path(),&flag,|_|Ok(())).expect("verified multi-block download");
                    assert_eq!(std::fs::read(&receipt.local_path).unwrap(),payload);
                    assert!(session.download_offer(&offer,folder.path(),&flag,|_|Ok(())).is_err());
                    assert_eq!(std::fs::read(&receipt.local_path).unwrap(),payload);
                    println!("Rust lab: changed offer and cancelled transfer rejected; 640000 bytes verified; no overwrite");
                }
                _ => ()
            }
        } else if section == Section::Library {
            assert_eq!(list.source, "simulator");
            assert_eq!(list.items[0].id.as_deref(), Some("demo"));
        }
    }
    let discovery = DiscoveryQuery { offset:0, query:"A & B?".into(), kind:Some("port".into()), provider:Some("smoke".into()) };
    if expected == "simulator" && denied.is_empty() {
        assert!(status.store_discovery);
        let first = session.store_discovery(&discovery).expect("first discovery page");
        assert_eq!(first.total,51);
        assert_eq!(first.items.len(),50);
        assert_eq!(first.next_offset,Some(50));
        assert!(first.items.iter().all(|item| !item.installable && item.state=="requires_assets"));
        let last = session.store_discovery(&DiscoveryQuery { offset:50,..discovery }).expect("last discovery page");
        assert_eq!(last.items.len(),1);
        assert_eq!(last.next_offset,None);
    } else {
        assert!(!status.store_discovery);
        assert!(session.store_discovery(&discovery).is_err());
    }
    if expected == "simulator" && denied.is_empty() {
        assert!(status.companion_controls_simulated);
        let initial = session.companion().expect("companion snapshot");
        assert_eq!(initial.media.state, Playback::Stopped);
        assert_eq!(session.companion_media(MediaCommand::Play).unwrap().media.state,Playback::Playing);
        assert_eq!(session.companion_media(MediaCommand::Forward).unwrap().media.position_seconds,15);
        assert_eq!(session.companion_media(MediaCommand::Pause).unwrap().media.state,Playback::Paused);
        assert_eq!(session.companion_media(MediaCommand::Rewind).unwrap().media.position_seconds,0);
        assert_eq!(session.companion_media(MediaCommand::Stop).unwrap().media.state,Playback::Stopped);
        assert!(session.companion_text("a\n").is_err());
        assert!(session.companion_text(&"é".repeat(129)).is_err());
        session.companion_text("Olá").expect("UTF-8 acknowledgment");
    } else {
        assert!(!status.companion_controls_simulated);
        assert!(session.companion().is_err());
        assert!(session.companion_media(MediaCommand::Play).is_err());
        assert!(session.companion_text("Olá").is_err());
    }
    if expected == "simulator" {
        assert!(status.activity_simulated);
        let page = session.activity(0).expect("authenticated activity");
        let count = if denied.is_empty() { 6 } else { 0 };
        assert_eq!(page.items.len(),count);
        assert!(!page.gap);
        assert_eq!(page.next_cursor,count as u64);
        assert!(session.activity(page.next_cursor).unwrap().items.is_empty());
        if count > 0 {
            assert_eq!(page.items.last().unwrap().kind,nexus_core::activity::EventKind::KeyboardSubmitted);
        }
        assert!(session.activity(nexus_core::activity::MAX_CURSOR+1).is_err());
    } else {
        assert!(!status.activity_simulated);
        assert!(session.activity(0).is_err());
    }
    if expected == "simulator" && denied.is_empty() {
        assert!(status.player_simulated);
        let player=session.player().expect("authenticated profile");
        assert_eq!(player.player.gamerscore,150);
        assert_eq!(player.recent_games.len(),2);
        assert_eq!(player.recent_games[0].unlocked,2);
    } else {
        assert!(!status.player_simulated);
        assert!(session.player().is_err());
    }
    session.logout().expect("logout");
    println!("Rust lab: wrong pin rejected; pinned pairing/status/inventory/logout passed");
}
