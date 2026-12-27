from pathlib import Path
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView

from analyzer import analyze_otdr_file
from database import save_analysis, list_traces, get_trace_events


class FiberDashboard(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=14, spacing=10, **kwargs)

        self.add_widget(
            Label(
                text="[b]OTDR Rule-Based Diagnostics[/b]",
                markup=True,
                font_size="22sp",
                size_hint_y=None,
                height=44,
            )
        )

        self.status_label = Label(
            text="Ready — Select a .tsv or .csv trace file",
            size_hint_y=None,
            height=40,
        )
        self.add_widget(self.status_label)

        actions = BoxLayout(size_hint_y=None, height=48, spacing=8)
        btn_pick = Button(text="Choose Trace File")
        btn_pick.bind(on_press=self.open_file_chooser)

        btn_sample = Button(text="Analyze Sample TSV")
        btn_sample.bind(on_press=self.analyze_sample)

        btn_refresh = Button(text="Refresh History")
        btn_refresh.bind(on_press=lambda *_: self.refresh_history())

        actions.add_widget(btn_pick)
        actions.add_widget(btn_sample)
        actions.add_widget(btn_refresh)
        self.add_widget(actions)

        self.summary_label = Label(
            text="No trace analyzed in this session yet.",
            size_hint_y=None,
            height=120,
            halign="left",
            valign="top",
        )
        self.summary_label.bind(size=self._update_text_size)
        self.add_widget(self.summary_label)

        scroll = ScrollView()
        self.history_grid = GridLayout(cols=1, spacing=6, size_hint_y=None)
        self.history_grid.bind(minimum_height=self.history_grid.setter("height"))
        scroll.add_widget(self.history_grid)
        self.add_widget(scroll)

        self.refresh_history()

    def _update_text_size(self, instance, value):
        instance.text_size = (value[0], None)

    def open_file_chooser(self, *_):
        project_dir = str(Path(__file__).resolve().parent)
        chooser = FileChooserListView(path=project_dir, filters=["*.tsv", "*.csv"])
        box = BoxLayout(orientation="vertical", spacing=8, padding=8)
        box.add_widget(chooser)

        btn_ok = Button(text="Analyze Selected", size_hint_y=None, height=44)
        popup = Popup(title="Select OTDR File", content=box, size_hint=(0.9, 0.9))

        def _on_select(*_):
            if chooser.selection:
                popup.dismiss()
                self.run_pipeline(chooser.selection[0])

        btn_ok.bind(on_press=_on_select)
        box.add_widget(btn_ok)
        popup.open()

    def analyze_sample(self, *_):
        sample = Path(__file__).resolve().parent / "1x8splitter_0.2dBpKm_922pts_(1-2-3-4).tsv"
        self.run_pipeline(str(sample))

    def run_pipeline(self, file_path: str):
        try:
            result = analyze_otdr_file(file_path)
            trace_id = save_analysis(result)
            events = get_trace_events(trace_id)

            events_text = "\n".join(
                f"- {e['distance_km']} km | {e['delta_db']} dB | {e['event_type']}"
                for e in events
            ) or "No events above threshold."

            self.status_label.text = f"Saved Trace #{trace_id} — Status: {result['status']}"
            self.summary_label.text = (
                f"File: {result['filename']} | Points: {result['points_count']}\n"
                f"Distance: {result['total_distance_km']} km | "
                f"Loss: {result['total_loss_db']} dB | "
                f"Atten: {result['attenuation_db_per_km']} dB/km\n"
                f"Events:\n{events_text}"
            )
            self.refresh_history()
        except Exception as exc:
            self.status_label.text = f"Error: {exc}"

    def refresh_history(self):
        self.history_grid.clear_widgets()
        for t in list_traces():
            row = Label(
                text=(
                    f"#{t['id']} | {t['filename']} | {t['total_distance_km']} km | "
                    f"{t['attenuation_db_per_km']} dB/km | {t['status']} | {t['created_at']}"
                ),
                size_hint_y=None,
                height=36,
                halign="left",
            )
            row.bind(size=self._update_text_size)
            self.history_grid.add_widget(row)


class FiberApp(App):
    def build(self):
        self.title = "OTDR Rule-Based Diagnostics"
        return FiberDashboard()


if __name__ == "__main__":
    FiberApp().run()