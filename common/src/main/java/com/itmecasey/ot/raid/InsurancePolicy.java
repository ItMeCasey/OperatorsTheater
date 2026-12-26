package com.itmecasey.ot.raid;

/** Return-delay math for insured gear, kept free of Minecraft types for unit testing. */
final class InsurancePolicy {
    static final long MINUTE_MS = 60_000L;

    private InsurancePolicy() {
    }

    /** Returns the custom delay in real minutes when positive, or the non-negative default otherwise. */
    static int returnMinutes(int customMinutes, int defaultMinutes) {
        return customMinutes > 0 ? customMinutes : Math.max(0, defaultMinutes);
    }

    /** Returns the epoch-millisecond due time for a claim created at {@code nowMillis}. */
    static long dueAt(long nowMillis, int customMinutes, int defaultMinutes) {
        return nowMillis + returnMinutes(customMinutes, defaultMinutes) * MINUTE_MS;
    }
}
