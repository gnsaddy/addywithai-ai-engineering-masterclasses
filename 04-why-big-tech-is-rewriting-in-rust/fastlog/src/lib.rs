// lib.rs: the same scan in Rust, exported with a C interface.
// Build: rustc -O --crate-type cdylib --crate-name fastlog fastlog/src/lib.rs
use std::slice;

#[no_mangle]
pub extern "C" fn scan(ptr: *const u8, len: usize, out: *mut u64) {
    // Safety: Python passes a valid buffer and a 2-slot output array.
    let data = unsafe { slice::from_raw_parts(ptr, len) };
    let (mut errors, mut slow) = (0u64, 0u64);
    for line in data.split(|&b| b == b'\n') {
        let mut parts = line.split(|&b| b == b' ');
        let (status, ms) = match (parts.nth(3), parts.next()) {
            (Some(s), Some(m)) => (s, m),
            _ => continue,                     // short line: skip, no crash
        };
        if status == b"500" { errors += 1; }
        let ms: u64 = std::str::from_utf8(ms).ok()
            .and_then(|t| t.parse().ok()).unwrap_or(0);
        if ms > 500 { slow += 1; }
    }
    unsafe { *out = errors; *out.add(1) = slow; }
}
