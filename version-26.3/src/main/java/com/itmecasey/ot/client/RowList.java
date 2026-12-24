package com.itmecasey.ot.client;

import com.itmecasey.barelycore.api.client.Canvas;
import com.itmecasey.barelycore.api.client.CoreWidget;
import com.itmecasey.barelycore.api.client.MouseKey;
import com.itmecasey.barelycore.api.client.Panels;
import com.itmecasey.barelycore.api.client.widget.Scroller;
import com.itmecasey.barelycore.api.theme.Theme.Color;
import java.util.List;
import java.util.function.IntConsumer;
import java.util.function.Supplier;
import net.minecraft.network.chat.Component;

/** Rows of text with a second text at the right end, and a scroll bar. */
final class RowList extends CoreWidget {
    static final int ROW = 14;

    /** A row that is not {@code active} does nothing when it is clicked. */
    record Row(Component name, Component right, boolean marked, boolean active) {
    }

    private final Supplier<List<Row>> rows;
    private final IntConsumer pick;
    private final Scroller scroller;
    private boolean dragging;

    RowList(int x, int y, int width, int height, Component name, Supplier<List<Row>> rows, IntConsumer pick) {
        super(x, y, width, height, name);
        this.rows = rows;
        this.pick = pick;
        this.scroller = new Scroller(() -> rows.get().size() * ROW, height - 2, ROW);
    }

    private int barLeft() {
        return getX() + width - 1 - Scroller.WIDTH;
    }

    private int rowAt(double x, double y) {
        int index = (int) Math.floor((y - getY() - 1 + scroller.value()) / ROW);
        return x >= getX() + 1 && x < barLeft() && y >= getY() + 1 && y < getY() + height - 1 && index < rows.get().size() ? index : -1;
    }

    @Override
    protected void draw(Canvas canvas, int mouseX, int mouseY, float partialTick) {
        Panels.field(canvas, getX(), getY(), width, height);
        int right = barLeft();
        int hovered = rowAt(mouseX, mouseY);
        List<Row> all = rows.get();
        canvas.enableScissor(getX() + 1, getY() + 1, right, getY() + height - 1);
        for (int i = 0; i < all.size(); i++) {
            Row row = all.get(i);
            int y = getY() + 1 + i * ROW - scroller.value();
            if (row.marked) {
                canvas.fill(getX() + 1, y, right, y + ROW, canvas.color(Color.BUTTON));
                canvas.fill(getX() + 1, y, getX() + 3, y + ROW, canvas.color(Color.ACCENT));
            } else if (i == hovered && row.active) {
                canvas.fill(getX() + 1, y, right, y + ROW, canvas.color(Color.HOVER));
            }
            int end = right - 4 - canvas.textWidth(row.right);
            canvas.text(row.right, end, y + 3, canvas.color(row.active ? Color.ACCENT : Color.TEXT_MUTED));
            canvas.enableScissor(getX() + 1, getY() + 1, end - 3, getY() + height - 1);
            canvas.text(row.name, getX() + 7, y + 3, canvas.color(Color.TEXT));
            canvas.disableScissor();
        }
        canvas.disableScissor();
        scroller.draw(canvas, right, getY() + 1, height - 2);
    }

    @Override
    protected boolean click(double x, double y, MouseKey key) {
        if (key != MouseKey.LEFT) {
            return false;
        }
        if (x >= barLeft()) {
            dragging = true;
            scroller.grab(y, getY() + 1, height - 2);
            return true;
        }
        int row = rowAt(x, y);
        if (row >= 0 && rows.get().get(row).active) {
            pick.accept(row);
        }
        return true;
    }

    @Override
    protected void drag(double x, double y) {
        if (dragging) {
            scroller.drag(y, getY() + 1, height - 2);
        }
    }

    @Override
    protected void release() {
        dragging = false;
        scroller.release();
    }

    @Override
    protected boolean scroll(double amount) {
        scroller.wheel(amount);
        return true;
    }
}
