//! Guards the README's claim that ordinary lookups don't allocate.

use std::alloc::{GlobalAlloc, Layout, System};
use std::cell::Cell;
use std::hint::black_box;

thread_local! {
    static ALLOCATIONS: Cell<usize> = const { Cell::new(0) };
}

struct CountingAllocator;

// SAFETY: every call is forwarded unchanged to the system allocator.
unsafe impl GlobalAlloc for CountingAllocator {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        ALLOCATIONS.with(|count| count.set(count.get() + 1));
        unsafe { System.alloc(layout) }
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        unsafe { System.dealloc(ptr, layout) }
    }
}

#[global_allocator]
static ALLOCATOR: CountingAllocator = CountingAllocator;

fn allocations(f: impl FnOnce() -> bool) -> usize {
    let before = ALLOCATIONS.with(Cell::get);
    black_box(f());
    ALLOCATIONS.with(Cell::get) - before
}

#[test]
fn lowercase_lookups_do_not_allocate() {
    for email in [
        "someone@mailinator.com",
        "someone@example.com",
        "someone@a.b.c.d.mailinator.com",
        "not-an-email",
    ] {
        let count = allocations(|| dispocheck::is_disposable_email(black_box(email)));
        assert_eq!(count, 0, "{email} allocated");
    }
}

#[test]
fn uppercase_lookups_allocate_once() {
    let count = allocations(|| dispocheck::is_disposable_email(black_box("a@Mailinator.COM")));
    assert_eq!(count, 1);
}
