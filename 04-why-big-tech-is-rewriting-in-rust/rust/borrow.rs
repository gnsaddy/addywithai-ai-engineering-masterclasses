// borrow.rs: Rust stops a use-after-free at compile time.
// Run: rustc borrow.rs   (this file is MEANT to fail to compile)

fn main() {
    let order = String::from("order SB-1001");
    let r = &order;          // borrow: a read-only reference

    drop(order);             // free the memory while r still points to it

    println!("{}", r);       // C would read freed memory here. Rust refuses.
}
