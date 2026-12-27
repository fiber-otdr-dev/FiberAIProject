import kivy
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner
import requests

class FiberApp(BoxLayout):
    def __init__(self, **kwargs):
        super(FiberApp, self).__init__(**kwargs)
        self.orientation = 'vertical'
        self.padding = 20
        self.spacing = 10

        # Title
        self.add_widget(Label(text="[b]Fiber AI Fault Detector[/b]", markup=True, font_size='22sp'))

        # Fault Selection
        self.add_widget(Label(text="Select Fault Type:"))
        self.fault_spinner = Spinner(
            text='Normal',
            values=('Normal', 'High Attenuation', 'Connector Loss', 'Splice Loss', 'Fiber Break')
        )
        self.add_widget(self.fault_spinner)

        # Fiber Length Input
        self.add_widget(Label(text="Fiber Length (km):"))
        self.length_input = TextInput(text='5.0', multiline=False, input_filter='float')
        self.add_widget(self.length_input)

        # Fault Location Input
        self.add_widget(Label(text="Fault Location (km):"))
        self.location_input = TextInput(text='2.5', multiline=False, input_filter='float')
        self.add_widget(self.location_input)

        # Analyze Button
        self.btn = Button(text="Analyze Network & Run AI", background_color=(0, 0.6, 1, 1))
        self.btn.bind(on_press=self.analyze_fault)
        self.add_widget(self.btn)

        # Result Label
        self.result_label = Label(text="Result will appear here...", font_size='16sp')
        self.add_widget(self.result_label)

    def analyze_fault(self, instance):
        # API Server URL
        api_url = api_url = "http://127.0.0.1:8080/predict"
        
        payload = {
            "fault_type": self.fault_spinner.text,
            "fiber_length": float(self.length_input.text),
            "fault_location": float(self.location_input.text)
        }

        try:
            response = requests.post(api_url, json=payload, timeout=5)
            if response.status_code == 200:
                data = response.json()
                fault = data.get("predicted_fault")
                loc = data.get("estimated_location_km")
                self.result_label.text = f"Status: {fault}\nEstimated Location: {loc} km"
            else:
                self.result_label.text = "Error: Server Response Failed"
        except Exception as e:
            self.result_label.text = "Cannot connect to server! Ensure main_api.py is running"

class MainFiberApp(App):
    def build(self):
        return FiberApp()

if __name__ == '__main__':
    MainFiberApp().run()