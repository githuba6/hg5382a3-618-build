import sys
p = sys.argv[1]
s = open(p).read()
old = """	if ((reboot_mode == REBOOT_WARM || reboot_mode == REBOOT_SOFT) &&
	    psci_system_reset2_supported) {
		/*
		 * reset_type[31] = 0 (architectural)
		 * reset_type[30:0] = 0 (SYSTEM_WARM_RESET)
		 * cookie = 0 (ignored by the implementation)
		 */
		invoke_psci_fn(PSCI_FN_NATIVE(1_1, SYSTEM_RESET2), 0, 0, 0);
	} else {
		invoke_psci_fn(PSCI_0_2_FN_SYSTEM_RESET, 0, 0, 0);
	}
"""
new = """	/* HG5382A3 / BCM6856 ATF only implements vendor level-3 SYSTEM_RESET2 */
	invoke_psci_fn(PSCI_FN_NATIVE(1_1, SYSTEM_RESET2),
		       PSCI_1_1_RESET_TYPE_VENDOR_START | 3U, 0, 0);
"""
if new in s:
    print("ALREADY PATCHED")
elif old in s:
    s = s.replace(old, new, 1)
    open(p, "w").write(s)
    print("PATCHED")
else:
    print("PATTERN NOT FOUND"); sys.exit(1)
