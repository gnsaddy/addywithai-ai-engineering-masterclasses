// race_fixed.rs: share the counter safely with Arc + Mutex.
// Run: rustc -O race_fixed.rs && ./race_fixed
use std::sync::{Arc, Mutex};
use std::thread;

fn main() {
    let hits = Arc::new(Mutex::new(0));        // shared owner + a lock
    let mut workers = vec![];
    for _ in 0..4 {
        let h = Arc::clone(&hits);
        workers.push(thread::spawn(move || {
            for _ in 0..1000 { *h.lock().unwrap() += 1; }
        }));
    }
    for w in workers { w.join().unwrap(); }
    println!("hits = {}", *hits.lock().unwrap());  // always 4000
}
