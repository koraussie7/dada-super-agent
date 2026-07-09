# RealMythos Reasoning Examples

## CWE-119: Buffer Overflow — CVE-2017-15650 (musl libc)

### Vulnerable Code Pattern
```c
struct dpc_ctx {
    struct dp_addr addrs[48];  // MAX_ADDRS = 48
    int cnt;                   // no bounds check!
    char canon[256];
};

// DNS parse callback — ctx->cnt never checked against MAX_ADDRS
case RR_A:
    ctx->addrs[ctx->cnt++].addr = data;  // overflow!
    break;
```

### Reasoning Chain
1. **Input source**: DNS response (attacker-controlled)
2. **Data flow**: cnt is incremented per A/AAAA record, never checked < 48
3. **Missing boundary**: no `if (ctx->cnt >= MAX_ADDRS) return -1`
4. **Exploit**: Craft DNS response with 49+ A records → heap/stack overflow

---

## CWE-20: Input Validation — CVE-2013-0292 (D-Bus)

### Vulnerable Code Pattern
```c
// Signal filter — no sender verification!
dbus_g_proxy_manager_filter(connection, message, ...) {
    if (dbus_message_is_signal(message, "org.freedesktop.DBus", "NameOwnerChanged")) {
        // ❌ NO check: dbus_message_get_sender() == DBUS_SERVICE_DBUS
        dbus_g_proxy_manager_replace_name_owner(...);
    }
}
```

### Reasoning Chain
1. **Input source**: D-Bus signal from any local process
2. **Missing validation**: sender identity never checked
3. **Exploit**: Any user can forge NameOwnerChanged → redirect method calls

---

## CWE-362: Race Condition — CVE-2014-3509 (OpenSSL)

### Vulnerable Code Pattern
```c
// Thread 1: processes EC point formats extension
s->session->tlsext_ecpointformatlist = OPENSSL_malloc(len);
memcpy(s->session->tlsext_ecpointformatlist, data, len);

// Thread 2: reads the same pointer without lock
if (s->session->tlsext_ecpointformatlist) { /* use it */ }
```

### Reasoning Chain
1. **Shared resource**: s->session without proper locking
2. **TOCTOU**: Thread 1 frees+reallocates while Thread 2 reads
3. **Exploit**: Double-free or use-after-free via racing threads
