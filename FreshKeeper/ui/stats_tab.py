
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from core import inventory
from tkinter import ttk
import tkinter as tk
from types import SimpleNamespace

# 1. Set colors for different freshness zones
ZONE_COLORS = {
    "fresh": "#4caf50",
    "soon": "#ffc107",
    "today": "#f44336",
    "discard": "#9e9e9e"
}


# 2. Build the statistics page
def build_stats_tab(frame, app):
    app.stats_fig = Figure(figsize=(9, 4))

    app.stats_ax1 = app.stats_fig.add_subplot(1, 2, 1)
    app.stats_ax2 = app.stats_fig.add_subplot(1, 2, 2)

    app.stats_canvas = FigureCanvasTkAgg(app.stats_fig, master=frame)
    app.stats_canvas.get_tk_widget().pack(fill="both", expand=True)

    app.stats_label = ttk.Label(frame, text="")
    app.stats_label.pack(pady=10)

    refresh_stats_tab(app)


# 3. Refresh the statistics charts and information
def refresh_stats_tab(app):
    stats = inventory.waste_stats(app.inv)

    # 4. Clear the previous chart
    app.stats_ax1.clear()

    # 5. Prepare data for the freshness zone chart
    zone_names = ["Fresh", "Soon", "Today", "Discard"]
    zone_values = [
        stats["zones"]["fresh"],
        stats["zones"]["soon"],
        stats["zones"]["today"],
        stats["zones"]["discard"]
    ]

    zone_colors = [
        ZONE_COLORS["fresh"],
        ZONE_COLORS["soon"],
        ZONE_COLORS["today"],
        ZONE_COLORS["discard"]
    ]

    # 6. Draw the freshness zone chart
    app.stats_ax1.bar(zone_names, zone_values, color=zone_colors)
    app.stats_ax1.set_title("Items by zone")

    # 7. Draw the eaten and wasted chart
    app.stats_ax2.clear()

    status_names = ["Eaten", "Wasted"]
    status_values = [stats["eaten"], stats["wasted"]]

    app.stats_ax2.bar(
    status_names,
    status_values,
    color=["#4caf50", "#f44336"]
    )
    app.stats_ax2.set_title("Eaten vs Wasted")

    # 8. Update the charts and statistics label
    app.stats_canvas.draw()

    app.stats_label.config(
        text=f"Eaten: {stats['eaten']} | Wasted: {stats['wasted']} | Waste Rate: {stats['waste_rate']:.0%}"
    )


# 9. Test the statistics page
if __name__ == "__main__":
    root = tk.Tk()
    root.title("FreshKeeper Statistics")
    root.geometry("950x500")

    # 10. Create fake inventory data
    fake_data = {
        "sim_offset_days": 0,
        "items": [
            {"id": "001", "name": "banana", "zone": "fresh"},
            {"id": "002", "name": "milk", "zone": "soon"},
            {"id": "003", "name": "orange", "zone": "today"},
            {"id": "004", "name": "bread", "zone": "discard"},
            {"id": "005", "name": "tomato", "zone": "fresh"}
        ],
        "removed": [
            {"id": "006", "name": "egg", "reason": "eaten", "date": "2026-12-09"},
            {"id": "007", "name": "chicken", "reason": "eaten", "date": "2026-12-09"},
            {"id": "008", "name": "pork", "reason": "wasted", "date": "2026-12-09"}
        ]
    }

    # 11. Create a simple app object
    app = SimpleNamespace()
    app.inv = fake_data

    # 12. Create a frame and display the statistics page
    frame = ttk.Frame(root)
    frame.pack(fill="both", expand=True)
    build_stats_tab(frame, app)

    root.mainloop()
