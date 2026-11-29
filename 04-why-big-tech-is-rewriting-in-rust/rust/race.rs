// race.rs: two threads change one counter. Rust rejects the data race.
// Run: rustc race.rs   (this file is MEANT to fail to compile)
use std::thread;

fn main() {
    let mut hits = 0;
    let t = thread::spawn(|| {
        for _ in 0..1000 { hits += 1; }   // thread 1 writes hits
    });
    for _ in 0..1000 { hits += 1; }       // main thread writes hits too
    t.join().unwrap();
    println!("hits = {}", hits);
}
