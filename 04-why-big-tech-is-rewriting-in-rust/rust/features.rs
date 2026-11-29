// features.rs: memory safe is not bug free. An unwrap() on a bad
// config file panics; handling the error keeps the service up.
// Run: rustc -O features.rs && ./features
const MAX_FEATURES: usize = 200;

fn load(names: &[String]) -> Result<Vec<String>, String> {
    if names.len() > MAX_FEATURES {
        let n = names.len();
        return Err(format!("{} features, limit is {}", n, MAX_FEATURES));
    }
    Ok(names.to_vec())
}

fn file_with(n: usize) -> Vec<String> {
    (0..n).map(|i| format!("feature_{}", i)).collect()
}

fn main() {
    let good = load(&file_with(60)).unwrap();
    println!("loaded {} features", good.len());

    // v2: handle the error, keep the last good config
    let bad = file_with(260);
    let live = match load(&bad) {
        Ok(f) => f,
        Err(e) => {
            println!("rejected new file: {}; keeping last good config", e);
            good.clone()
        }
    };
    println!("serving with {} features", live.len());

    // v1: unwrap() on the same bad file
    let crash = load(&bad).unwrap();
    println!("never printed {}", crash.len());
}
