//! Bounded local metadata thumbnail response. No external URLs or file writes.
use serde::Deserialize;
use serde_json::Value;
use sha2::{Digest, Sha256};

const MAX_BYTES:usize=96*1024;
pub(crate) fn valid_id(s:&str)->bool{
    (1..=64).contains(&s.len())&&s.bytes().all(|b|b.is_ascii_alphanumeric()||b==b'-'||b==b'_')
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Reply{provider_id:String,item_id:String,format:String,sha256:String,data_hex:String}
pub(crate) fn parse(raw:Value,provider:&str,item:&str)->Result<Vec<u8>,String>{
    let err=||"Capa remota inválida.".to_string();
    let r:Reply=serde_json::from_value(raw).map_err(|_|err())?;
    if r.provider_id!=provider||r.item_id!=item||r.format!="png"||
        r.data_hex.len()<66||r.data_hex.len()>MAX_BYTES*2||r.data_hex.len()%2!=0||
        !r.data_hex.bytes().all(|x|x.is_ascii_hexdigit()) {return Err(err());}
    let data:Vec<u8>=(0..r.data_hex.len()).step_by(2)
        .map(|i|u8::from_str_radix(&r.data_hex[i..i+2],16).map_err(|_|err())).collect::<Result<_,_>>()?;
    if &data[..16]!=b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" {return Err(err());}
    let w=u32::from_be_bytes(data[16..20].try_into().map_err(|_|err())?);
    let h=u32::from_be_bytes(data[20..24].try_into().map_err(|_|err())?);
    if !(1..=320).contains(&w)||!(1..=440).contains(&h)||format!("{:x}",Sha256::digest(&data))!=r.sha256{
        return Err(err());
    }
    Ok(data)
}

#[cfg(test)]
mod tests{
    use super::*;
    use serde_json::json;
    #[test]
    fn validate_identity_digest_and_dimensions(){
        let mut data=b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR".to_vec();
        data.extend_from_slice(&1u32.to_be_bytes());
        data.extend_from_slice(&1u32.to_be_bytes());
        data.resize(33,0);
        let reply=json!({"provider_id":"demo","item_id":"one","format":"png",
          "sha256":format!("{:x}",Sha256::digest(&data)),
          "data_hex":data.iter().map(|b|format!("{b:02x}")).collect::<Vec<_>>().join("")});
        assert_eq!(parse(reply.clone(),"demo","one").unwrap(),data);
        assert!(parse(reply.clone(),"other","one").is_err());
        let mut bad=reply;bad["sha256"]=json!("0".repeat(64));
        assert!(parse(bad,"demo","one").is_err());
        assert!(!valid_id("../one"));
    }
}
