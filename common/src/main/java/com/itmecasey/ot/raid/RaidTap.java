package com.itmecasey.ot.raid;

/** Single-tap vs double-tap state machine for the raid status key (O). */
public final class RaidTap {
    public static final int DOUBLE_TAP_TICKS = 8;
    public static final int SHOW_TICKS = 100;

    public enum Mode {
        NONE,
        TIME,
        EXTRACTS
    }

    private Mode mode = Mode.NONE;
    private int showTicks;
    private int pendingTicks;

    public void enterRaid() {
        mode = Mode.TIME;
        showTicks = SHOW_TICKS;
        pendingTicks = 0;
    }

    public void press() {
        if (pendingTicks > 0) {
            mode = Mode.EXTRACTS;
            pendingTicks = 0;
            showTicks = SHOW_TICKS;
        } else {
            mode = Mode.TIME;
            pendingTicks = DOUBLE_TAP_TICKS;
            showTicks = SHOW_TICKS;
        }
    }

    public void tick() {
        if (pendingTicks > 0) {
            pendingTicks--;
        }
        if (showTicks > 0) {
            showTicks--;
            if (showTicks == 0) {
                mode = Mode.NONE;
            }
        }
    }

    public void clear() {
        mode = Mode.NONE;
        showTicks = 0;
        pendingTicks = 0;
    }

    public Mode mode() {
        return mode;
    }

    public int showTicks() {
        return showTicks;
    }

    public boolean showing() {
        return showTicks > 0 && mode != Mode.NONE;
    }

    public boolean showExtracts() {
        return showing() && mode == Mode.EXTRACTS;
    }

    public boolean isDoubleTapWindow() {
        return pendingTicks > 0;
    }
}
