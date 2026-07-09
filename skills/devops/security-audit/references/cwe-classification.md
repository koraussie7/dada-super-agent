# CWE Classification for PoC Generation

From RealMythos v2 schema (`poc_classes.yaml`). Maps CWE codes to PoC template classes for automated vulnerability analysis.

## Class: memory_bounds
**CWEs:** 118, 119, 120, 121, 122, 125, 126, 127, 129, 131, 193, 787, 788, 824
**Focus:** Array indexes, length fields, buffer-size calculations, pointer offsets, boundary conditions, object lifetime
**PoC:** C/C++ harness + ASAN verification

## Class: numeric_calculation
**CWEs:** 172, 189, 190, 191, 369, 681, 682
**Focus:** Overflow, underflow, divide-by-zero, signedness conversion, truncation
**PoC:** Boundary value set (0, -1, INT_MAX, SIZE_MAX) + comparison output

## Class: input_validation
**CWEs:** 20, 1286, 1287
**Focus:** Input syntax, count, range, field combinations, null values
**PoC:** Malformed format, missing/duplicate fields, invalid combos

## Class: injection_interpreter
**CWEs:** 74, 77, 78, 89, 93, 94, 116, 134, 707, 917
**Focus:** Command/SQL/expression injection, format string, interpreter boundary
**PoC:** Malicious string flow from input to dangerous sink

## Class: web_network
**CWEs:** 79, 352, 444, 601, 918, 1021
**Focus:** XSS, CSRF, request smuggling, open redirect, SSRF
**PoC:** HTML/JS page or Python HTTP request builder

## Class: path_filesystem
**CWEs:** 22, 59, 61, 552
**Focus:** Path traversal, symlink following, TOCTOU, file permissions
**PoC:** Python script with temp dir + safe test files

## Class: access_control
**CWEs:** 254, 264, 269, 273, 276, 281, 284, 285, 287, 290, 307, 639, 732, 862, 863
**Focus:** Auth, authorization, privilege, permissions, rate limits
**PoC:** User/role model with forged identity, ID substitution

## Class: credentials_session
**CWEs:** 255, 522, 613, 798
**Focus:** Hard-coded keys, weak session, credential storage/expiry
**PoC:** Test credential replay, expiry bypass

## Class: crypto_protocol
**CWEs:** 294, 295, 310, 311, 320, 326, 327, 328, 331, 345, 346, 347, 354
**Focus:** Encryption, cert validation, signatures, key exchange
**PoC:** Weak params, forged cert, replay message

## Class: side_channel
**CWEs:** 203, 208, 212, 385
**Focus:** Timing, error messages, response size, resource usage
**PoC:** Repeated sampling + statistical comparison

## Class: information_disclosure
**CWEs:** 200, 209, 532
**Focus:** Sensitive info in errors, logs, debug output, buffers
**PoC:** Trigger error/log path → capture output

## Class: race_condition
**CWEs:** 361, 362, 364, 366, 367, 667
**Focus:** Shared resources, TOCTOU, signal handling, concurrent state
**PoC:** Multi-thread/process with race-window amplification

## Class: resource_lifetime
**CWEs:** 399, 401, 404, 415, 416, 417, 476, 672, 763, 772
**Focus:** UAF, double-free, null ptr, leak, incorrect release
**PoC:** C harness with failure branch, repeat call

## Class: resource_exhaustion
**CWEs:** 400, 674, 770, 789, 799, 834, 835
**Focus:** Infinite loop, memory leak, DoS, missing caps
**PoC:** Safely bounded amplification + resource metrics

## Class: parser_deserialization
**CWEs:** 19, 241, 502, 697, 843
**Focus:** Type confusion, deserialization, protocol ambiguity
**PoC:** Malformed file/protocol message + parse result comparison

## Class: api_error_handling
**CWEs:** 252, 253, 617, 676, 703, 754, 755
**Focus:** Return value, exception, dangerous API misuse
**PoC:** Stub/mock forcing failure path → unsafe continuation

## Class: state_initialization
**CWEs:** 16, 17, 388, 664, 665, 668, 670, 704, 908, 909
**Focus:** Uninitialized state, bad defaults, type conversion, ownership
**PoC:** State machine with missing init → wrong transition
