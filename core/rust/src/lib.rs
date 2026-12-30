//! Bounded, unauthenticated LAN discovery. No console commands or trust decisions.
use serde::{Deserialize, Serialize};
use std::{
    collections::BTreeMap,
    io,
    net::{IpAddr, Ipv4Addr, SocketAddr, UdpSocket},
    time::{Duration, Instant},
};

pub const DISCOVERY_PORT: u16 = 47361;
const QUERY: &[u8] = b"NEXUS360_DISCOVER_V1";
const MAX_PACKET: usize = 512;
const MAX_RESULTS: usize = 64;
const MAX_READS: usize = 512;

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct DetectedConsole {
    pub host: String,
    pub port: u16,
    pub name: String,
    pub mode: String,
    pub pairing_available: bool,
}
#[derive(Deserialize)]
struct Announcement {
    protocol: u8,
    port: u16,
    name: String,
    mode: String,
    pairing: Option<bool>,
}

pub fn parse_announcement(source: IpAddr, bytes: &[u8]) -> Option<DetectedConsole> {
    if bytes.len() > MAX_PACKET || source.is_unspecified() || source.is_multicast() {
        return None;
    }
    let msg: Announcement = serde_json::from_slice(bytes).ok()?;
    let bounded = |s: &str, max| {
        !s.trim().is_empty() && s.chars().count() <= max && !s.chars().any(char::is_control)
    };
    if msg.protocol != 1 || !bounded(&msg.name, 80) || !bounded(&msg.mode, 48) {
        return None;
    }
    if msg.mode == "native-probe" {
        if msg.port != 0 || msg.pairing != Some(false) {
            return None;
        }
    } else if msg.port == 0 {
        return None;
    }
    Some(DetectedConsole {
        host: source.to_string(),
        port: msg.port,
        name: msg.name,
        mode: msg.mode,
        // Only an explicit advertisement counts; never an authenticated capability.
        pairing_available: msg.port != 0 && msg.pairing == Some(true),
    })
}

/// Validate only a numerical endpoint. Never connects or resolves DNS.
pub fn endpoint(host: &str, port: u16) -> Result<String, &'static str> {
    let ip = host.trim().parse::<IpAddr>().map_err(|_| "Informe um endereço IP numérico.")?;
    if port == 0 || ip.is_unspecified() || ip.is_multicast()
        || ip == IpAddr::V4(Ipv4Addr::BROADCAST)
    {
        return Err("IP ou porta inválidos.");
    }
    Ok(SocketAddr::new(ip, port).to_string())
}

pub fn discover() -> io::Result<Vec<DetectedConsole>> {
    let targets = [
        SocketAddr::from((Ipv4Addr::BROADCAST, DISCOVERY_PORT)),
        SocketAddr::from((Ipv4Addr::LOCALHOST, DISCOVERY_PORT)),
    ];
    scan(&targets, Duration::from_secs(2))
}

fn scan(targets: &[SocketAddr], duration: Duration) -> io::Result<Vec<DetectedConsole>> {
    let socket = UdpSocket::bind((Ipv4Addr::UNSPECIFIED, 0))?;
    socket.set_broadcast(true)?;
    let mut sent = false;
    let mut last_error = None;
    for target in targets {
        match socket.send_to(QUERY, target) {
            Ok(_) => sent = true,
            Err(error) => last_error = Some(error),
        }
    }
    if !sent {
        return Err(last_error.unwrap_or_else(|| io::Error::new(io::ErrorKind::InvalidInput, "No targets")));
    }
    let deadline = Instant::now() + duration;
    let mut found = BTreeMap::new();
    // One extra byte detects oversized UDP datagrams on platforms that truncate.
    let mut buffer = [0; MAX_PACKET + 1];
    for _ in 0..MAX_READS {
        let remaining = deadline.saturating_duration_since(Instant::now());
        if remaining.is_zero() || found.len() >= MAX_RESULTS {
            break;
        }
        socket.set_read_timeout(Some(remaining))?;
        match socket.recv_from(&mut buffer) {
            Ok((len, source)) => {
                if let Some(device) = parse_announcement(source.ip(), &buffer[..len]) {
                    found.entry((source.ip(), device.port)).or_insert(device);
                }
            }
            Err(e) if matches!(e.kind(), io::ErrorKind::WouldBlock | io::ErrorKind::TimedOut) => break,
            // Windows may reject oversized datagrams rather than truncate.
            Err(e) if e.kind() == io::ErrorKind::Interrupted || e.raw_os_error() == Some(10040) => continue,
            Err(e) => return Err(e),
        }
    }
    Ok(found.into_values().collect())
}

#[cfg(test)]
mod tests {
    use super::*;
    const VALID: &[u8] = br#"{"protocol":1,"port":47360,"name":"Laboratorio","mode":"cpp-host","pairing":true}"#;
    fn parse(bytes: &[u8]) -> Option<DetectedConsole> {
        parse_announcement(Ipv4Addr::LOCALHOST.into(), bytes)
    }
    #[test]
    fn discovery_uses_sender_not_advertised_host() {
        let data = br#"{"protocol":1,"port":47360,"name":"Laboratorio","mode":"cpp-host","pairing":true,"host":"192.0.2.1"}"#;
        let item = parse(data).unwrap();
        assert_eq!(item.host, "127.0.0.1");
        assert!(item.pairing_available);
    }
    #[test]
    fn rejects_bad_packets() {
        for data in [
            br#"{"protocol":2,"port":47360,"name":"x","mode":"simulator"}"#.as_slice(),
            br#"{"protocol":1,"port":65536,"name":"x","mode":"simulator"}"#.as_slice(),
            br#"{"protocol":1,"port":0,"name":"x","mode":"simulator"}"#.as_slice(),
            br#"{"protocol":1,"port":1,"name":"x","mode":"native-probe","pairing":true}"#.as_slice(),
            b"not json".as_slice(),
        ] {
            assert!(parse(data).is_none());
        }
        assert!(parse(&[0; 513]).is_none());
    }
    #[test]
    fn diagnostic_never_advertises_pairing() {
        let probe = parse(br#"{"protocol":1,"port":0,"name":"Probe","mode":"native-probe","pairing":false}"#).unwrap();
        assert!(!probe.pairing_available);
        assert!(!parse(br#"{"protocol":1,"port":47360,"name":"x","mode":"unknown"}"#).unwrap().pairing_available);
    }
    #[test]
    fn manual_endpoint_is_numeric() {
        assert_eq!(endpoint("192.168.0.10", 47360), Ok("192.168.0.10:47360".into()));
        assert_eq!(endpoint("::1", 47360), Ok("[::1]:47360".into()));
        for host in ["example.org", "http://127.0.0.1", "0.0.0.0", "255.255.255.255", "224.0.0.1"] {
            assert!(endpoint(host, 47360).is_err());
        }
        assert!(endpoint("127.0.0.1", 0).is_err());
    }
    #[test]
    fn real_udp_loopback_deduplicates_and_ignores_invalid() {
        let server = UdpSocket::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
        server.set_read_timeout(Some(Duration::from_secs(3))).unwrap();
        let target = server.local_addr().unwrap();
        let handle = std::thread::spawn(move || {
            let mut buf = [0; 128];
            let (len, peer) = server.recv_from(&mut buf).unwrap();
            assert_eq!(&buf[..len], QUERY);
            server.send_to(b"invalid", peer).unwrap();
            server.send_to(VALID, peer).unwrap();
            server.send_to(VALID, peer).unwrap();
        });
        let result = scan(&[target], Duration::from_secs(1)).unwrap();
        handle.join().unwrap();
        assert_eq!(result.len(), 1);
        assert_eq!(result[0], parse(VALID).unwrap());
    }
}

pub mod session;

pub mod inventory;

pub mod transfer;

pub mod store_discovery;
mod store_artwork;

pub mod companion;

pub mod activity;
pub mod player;

pub mod direct_store;

