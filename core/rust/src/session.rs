//! Explicitly pinned lab TLS. Fixed routes; no general-purpose HTTP API.
use reqwest::{blocking::Client, redirect::Policy, Method};
use rustls::{
    client::danger::{HandshakeSignatureValid, ServerCertVerified, ServerCertVerifier},
    crypto::{verify_tls12_signature, verify_tls13_signature, WebPkiSupportedAlgorithms},
    pki_types::{CertificateDer, ServerName, UnixTime},
    ClientConfig, DigitallySignedStruct, Error as TlsError, SignatureScheme,
};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{io::Read, net::IpAddr, sync::Arc, time::{Duration, Instant}};
use zeroize::Zeroizing;
use crate::activity::{self, ActivityPage};
use crate::player::{self, PlayerSnapshot};
use crate::companion::{self, MediaCommand, Snapshot};
use crate::inventory::{self, Inventory, Section};
use crate::store_discovery::{self, DiscoveryPage, DiscoveryQuery};
use crate::store_artwork;
use crate::transfer::{self, OfferSelection, Progress, Receipt};
use std::{path::Path, sync::atomic::AtomicBool};

const MAX_RESPONSE: usize = 256 * 1024;

fn pin_bytes(value: &str) -> Result<[u8; 32], String> {
    let clean: String = value.trim().chars().filter(|c| *c != ':').collect();
    if clean.len() != 64 || !clean.bytes().all(|b| b.is_ascii_hexdigit()) {
        return Err("Informe a impressão digital SHA-256 de 64 dígitos hexadecimais.".into());
    }
    let mut out = [0; 32];
    for (i, byte) in out.iter_mut().enumerate() {
        *byte = u8::from_str_radix(&clean[i * 2..i * 2 + 2], 16)
            .map_err(|_| "Impressão digital inválida.".to_string())?;
    }
    Ok(out)
}
fn local_ip(host: &str) -> bool {
    match host.trim().parse::<IpAddr>() {
        Ok(IpAddr::V4(ip)) => ip.is_private() || ip.is_loopback() || ip.is_link_local(),
        Ok(IpAddr::V6(ip)) => ip.is_loopback() || (ip.segments()[0] & 0xfe00) == 0xfc00,
        Err(_) => false,
    }
}
#[derive(Debug)]
struct PinnedVerifier {
    expected: [u8; 32],
    algorithms: WebPkiSupportedAlgorithms,
}
impl ServerCertVerifier for PinnedVerifier {
    fn verify_server_cert(
        &self, end_entity: &CertificateDer<'_>, _: &[CertificateDer<'_>],
        _: &ServerName<'_>, _: &[u8], _: UnixTime,
    ) -> Result<ServerCertVerified, TlsError> {
        let actual: [u8; 32] = Sha256::digest(end_entity.as_ref()).into();
        if actual != self.expected {
            return Err(TlsError::General("Nexus certificate fingerprint mismatch".into()));
        }
        // Out-of-band exact leaf pin is the laboratory trust anchor. There is no
        // CA, DNS-name or expiry fallback. Signature checks below are mandatory.
        Ok(ServerCertVerified::assertion())
    }
    fn verify_tls12_signature(&self, message: &[u8], cert: &CertificateDer<'_>, dss: &DigitallySignedStruct)
        -> Result<HandshakeSignatureValid, TlsError> {
        verify_tls12_signature(message, cert, dss, &self.algorithms)
    }
    fn verify_tls13_signature(&self, message: &[u8], cert: &CertificateDer<'_>, dss: &DigitallySignedStruct)
        -> Result<HandshakeSignatureValid, TlsError> {
        verify_tls13_signature(message, cert, dss, &self.algorithms)
    }
    fn supported_verify_schemes(&self) -> Vec<SignatureScheme> {
        self.algorithms.supported_schemes()
    }
}
fn pinned_client(pin: [u8; 32]) -> Result<Client, String> {
    let provider = Arc::new(rustls::crypto::ring::default_provider());
    let verifier = PinnedVerifier { expected: pin, algorithms: provider.signature_verification_algorithms };
    let tls = ClientConfig::builder_with_provider(provider)
        .with_safe_default_protocol_versions().map_err(|_| "TLS indisponível.".to_string())?
        .dangerous().with_custom_certificate_verifier(Arc::new(verifier)).with_no_client_auth();
    Client::builder()
        .use_preconfigured_tls(tls)
        .https_only(true).no_proxy().redirect(Policy::none()).http1_only()
        .connect_timeout(Duration::from_secs(4)).timeout(Duration::from_secs(8))
        .pool_max_idle_per_host(0)
        .build().map_err(|_| "Não foi possível preparar o cliente TLS.".into())
}
fn safe_text(value: Option<String>, max: usize) -> Option<String> {
    value.filter(|s| !s.trim().is_empty() && s.chars().count() <= max && !s.chars().any(char::is_control))
}

#[derive(Deserialize)]
struct PairReply { token: String, expires_in: u64 }
#[derive(Deserialize)]
struct StatusReply {
    mode: String,
    dashboard: Option<String>,
    title: Option<String>,
    cpu_c: Option<f64>,
    gpu_c: Option<f64>,
    storage_bytes: Option<u64>,
    #[serde(default)]
    capabilities: Vec<String>,
}
#[derive(Debug, Serialize)]
pub struct StatusSummary {
    pub mode: String,
    pub dashboard: Option<String>,
    pub title: Option<String>,
    pub cpu_c: Option<f64>,
    pub gpu_c: Option<f64>,
    pub storage_bytes: Option<u64>,
    pub endpoint: String,
    pub capabilities: Vec<Section>,
    pub store_discovery: bool,
    pub store_artwork: bool,
    pub companion_controls_simulated: bool,
    pub activity_simulated: bool,
    pub player_simulated: bool,
}

pub struct Session {
    client: Client,
    base: String,
    endpoint: String,
    token: Zeroizing<String>,
    expires: Instant,
}
impl Session {
    pub fn pair(host: &str, port: u16, fingerprint: &str, code: &str) -> Result<Self, String> {
        let endpoint = crate::endpoint(host, port).map_err(str::to_string)?;
        if !local_ip(host) {
            return Err("Nesta prévia, use apenas IP privado ou de laboratório local.".into());
        }
        let pin = pin_bytes(fingerprint)?;
        let code = code.trim();
        if code.len() != 32 || !code.bytes().all(|b| b.is_ascii_hexdigit()) {
            return Err("Informe o código local de 32 dígitos hexadecimais.".into());
        }
        let client = pinned_client(pin)?;
        let base = format!("https://{endpoint}");
        let response = request(&client, &base, Method::POST, "/v1/pair", None, Some(json!({"code":code})))?;
        let reply: PairReply = serde_json::from_value(response).map_err(|_| "Resposta de pareamento inválida.".to_string())?;
        let token = Zeroizing::new(reply.token);
        if !(32..=128).contains(&token.len())
            || !token.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_')
            || !(1..=3600).contains(&reply.expires_in) {
            return Err("Sessão inválida.".into());
        }
        Ok(Self { client, base, endpoint, token, expires: Instant::now() + Duration::from_secs(reply.expires_in) })
    }
    pub fn status(&self) -> Result<StatusSummary, String> {
        if Instant::now() >= self.expires {
            return Err("Sessão expirada. Pareie novamente.".into());
        }
        let result = request(&self.client, &self.base, Method::GET, "/v1/status", Some(self.token.as_str()), None)?;
        let reply: StatusReply = serde_json::from_value(result).map_err(|_| "Resposta de status inválida.".to_string())?;
        let companion_controls_simulated = companion::available(&reply.mode, &reply.capabilities);
        let activity_simulated = activity::available(&reply.mode, &reply.capabilities);
        let player_simulated = player::available(&reply.mode, &reply.capabilities);
        Ok(StatusSummary {
            mode: safe_text(Some(reply.mode), 48).ok_or("Modo inválido.")?,
            dashboard: safe_text(reply.dashboard, 120),
            title: safe_text(reply.title, 120),
            cpu_c: reply.cpu_c.filter(|v| (0.0..=150.0).contains(v)),
            gpu_c: reply.gpu_c.filter(|v| (0.0..=150.0).contains(v)),
            storage_bytes: reply.storage_bytes,
            endpoint: self.endpoint.clone(),
            companion_controls_simulated,
            activity_simulated,
            player_simulated,
            store_discovery: reply.capabilities.iter().any(|c| c == "store_discovery"),
            store_artwork: reply.capabilities.iter().any(|c| c == "store_artwork"),
            capabilities: Section::ALL.into_iter().filter(|s| reply.capabilities.iter().any(|c| c == s.capability())).collect(),
        })
    }
    /// Re-check capabilities over authenticated TLS before every read. No route
    /// or identifier may be supplied by the UI other than the fixed section enum.
    pub fn inventory(&self, section: Section) -> Result<Inventory, String> {
        let status = self.status()?;
        if !status.capabilities.contains(&section) {
            return Err("O serviço não anunciou esta capacidade.".into());
        }
        let result = request(&self.client, &self.base, Method::GET, section.path(), Some(self.token.as_str()), None)?;
        inventory::parse(section, &status.mode, result)
    }
    /// Read metadata only. Each request rechecks the authenticated capability.
    pub fn store_discovery(&self, query: &DiscoveryQuery) -> Result<DiscoveryPage, String> {
        let parameters = query.parameters()?;
        if !self.status()?.store_discovery {
            return Err("O serviço não anunciou a loja de descoberta.".into());
        }
        let result = request_with_query(&self.client, &self.base, Method::GET,
            "/v1/store/discovery", Some(self.token.as_str()), None, &parameters)?;
        store_discovery::parse(result, query)
    }
    pub fn store_artwork(&self, provider:&str,item:&str)->Result<Vec<u8>,String>{
        if !store_artwork::valid_id(provider)||!store_artwork::valid_id(item)||!self.status()?.store_artwork{
            return Err("Capa da sessão indisponível.".into());
        }
        let raw=request_with_query(&self.client,&self.base,Method::GET,"/v1/store/artwork",
            Some(self.token.as_str()),None,&[("provider",provider.into()),("item",item.into())])?;
        store_artwork::parse(raw,provider,item)
    }
    /// Read the fixed player endpoint only with an authenticated simulation capability.
    pub fn player(&self) -> Result<PlayerSnapshot, String> {
        if !self.status()?.player_simulated {
            return Err("Perfil simulado indisponível.".into());
        }
        player::parse(request(&self.client,&self.base,Method::GET,
            "/v1/player",Some(self.token.as_str()),None)?)
    }
    /// Read only simulated events after the last confirmed cursor.
    pub fn activity(&self, after: u64) -> Result<ActivityPage, String> {
        if after > activity::MAX_CURSOR || !self.status()?.activity_simulated {
            return Err("Atividades simuladas indisponíveis ou cursor inválido.".into());
        }
        let result = request_with_query(&self.client,&self.base,Method::GET,
            "/v1/activity",Some(self.token.as_str()),None,&[("after",after.to_string()),("limit","50".into())])?;
        activity::parse(result,after)
    }
    /// Recheck capability on each operation; this API is never native Xbox input.
    pub fn companion(&self) -> Result<Snapshot, String> {
        if !self.status()?.companion_controls_simulated {
            return Err("O serviço não anunciou a segunda tela de simulação.".into());
        }
        companion::parse(request(&self.client,&self.base,Method::GET,
            "/v1/companion",Some(self.token.as_str()),None)?)
    }
    pub fn companion_media(&self, command: MediaCommand) -> Result<Snapshot, String> {
        self.companion()?;
        companion::parse(request(&self.client,&self.base,Method::POST,
            "/v1/companion/media",Some(self.token.as_str()),Some(json!({"command":command})))?)
    }
    pub fn companion_text(&self, text: &str) -> Result<(), String> {
        companion::validate_text(text)?;
        if !self.companion()?.keyboard_open {
            return Err("Campo de teclado indisponível.".into());
        }
        companion::parse_ack(request(&self.client,&self.base,Method::POST,
            "/v1/companion/text",Some(self.token.as_str()),Some(json!({"text":text})))?,text.len())
    }
    /// Download only an exact, freshly advertised local offer after explicit selection.
    pub fn download_offer(&self, offer: &OfferSelection, folder: &Path, cancel: &AtomicBool,
        progress: impl FnMut(Progress)->Result<(),String>) -> Result<Receipt,String> {
        offer.validate()?;
        let listing=self.inventory(Section::Downloads)?;
        let id=offer.id.to_string();
        if listing.source!="local_offers" || !listing.items.iter().any(|x|x.id.as_deref()==Some(id.as_str()) && x.name==offer.name && x.size_bytes==Some(offer.size_bytes) && x.sha256.as_deref()==Some(offer.sha256.as_str())) {
            return Err("A oferta não está mais disponível ou mudou. Atualize a lista.".into());
        }
        transfer::receive(offer,folder,cancel,|offset,expected|{
            if Instant::now()>=self.expires { return Err("Sessão expirada.".into()); }
            let route=format!("/v1/downloads/{}/{}",offer.id,offset);
            let raw=request(&self.client,&self.base,Method::GET,&route,Some(self.token.as_str()),None)?;
            transfer::decode_chunk(raw,offer.id,offset,expected)
        },progress)
    }
    /// Consumes local session regardless of the remote reply.
    pub fn logout(self) -> Result<(), String> {
        let reply = request(&self.client, &self.base, Method::POST, "/v1/logout", Some(self.token.as_str()), Some(json!({})))?;
        if reply.get("ok").and_then(Value::as_bool) != Some(true) { return Err("Revogação não confirmada.".into()); }
        Ok(())
    }
}
fn request(client: &Client, base: &str, method: Method, path: &str, token: Option<&str>, data: Option<Value>) -> Result<Value, String> {
    request_with_query(client, base, method, path, token, data, &[])
}
fn request_with_query(client: &Client, base: &str, method: Method, path: &str, token: Option<&str>,
    data: Option<Value>, query: &[(&str, String)]) -> Result<Value, String> {
    let mut req = client.request(method, format!("{base}{path}"));
    if !query.is_empty() { req = req.query(query); }
    if let Some(token) = token { req = req.bearer_auth(token); }
    if let Some(data) = data { req = req.json(&data); }
    let response = req.send().map_err(|_| "Falha de conexão TLS ou impressão digital divergente. Confira a identidade local.".to_string())?;
    if response.status().as_u16() != 200 {
        return Err(format!("Operação recusada (HTTP {}).", response.status().as_u16()));
    }
    if response.content_length().is_some_and(|n| n > MAX_RESPONSE as u64) {
        return Err("Resposta acima do limite.".into());
    }
    let mut bytes = Zeroizing::new(Vec::new());
    response.take((MAX_RESPONSE + 1) as u64).read_to_end(&mut bytes)
        .map_err(|_| "Não foi possível ler a resposta.".to_string())?;
    if bytes.len() > MAX_RESPONSE { return Err("Resposta acima do limite.".into()); }
    serde_json::from_slice(&bytes).map_err(|_| "JSON de resposta inválido.".into())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn validates_pin() {
        assert_eq!(pin_bytes(&"AB:".repeat(32)).unwrap(), [0xab; 32]);
        assert!(pin_bytes(&"x".repeat(64)).is_err());
        assert!(pin_bytes("0011").is_err());
    }
    #[test]
    fn limits_target_to_local_network() {
        assert!(local_ip("192.168.1.10"));
        assert!(local_ip("127.0.0.1"));
        assert!(local_ip("::1"));
        assert!(local_ip("fd00::1"));
        assert!(!local_ip("8.8.8.8"));
        assert!(!local_ip("example.org"));
    }
    #[test]
    fn exact_leaf_fingerprint_required() {
        let data = CertificateDer::from(vec![1, 2, 3]);
        let algorithms = rustls::crypto::ring::default_provider().signature_verification_algorithms;
        let expected: [u8;32] = Sha256::digest(data.as_ref()).into();
        let good = PinnedVerifier { expected, algorithms };
        let bad = PinnedVerifier { expected: [0;32], algorithms };
        let name = ServerName::try_from("localhost").unwrap();
        assert!(good.verify_server_cert(&data, &[], &name, &[], UnixTime::now()).is_ok());
        assert!(bad.verify_server_cert(&data, &[], &name, &[], UnixTime::now()).is_err());
    }
}

