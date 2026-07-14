import json
import threading
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.clock import Clock
import websockets

# Bu kütüphaneler sadece Android telefonda çalışır, bilgisayarda hata vermemesi için korumaya aldık
try:
    from jnius import autoclass
    from android.permissions import request_permissions, Permission
    ANDROID_MOD = True
except ImportError:
    ANDROID_MOD = False

class SoforUygulamasi(App):
    def build(self):
        self.ws = None
        self.connected = False
        
        # Telefon ekran tasarımı (Basit ve anlaşılır)
        self.layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        
        self.status_label = Label(text="Sunucuya Bağlı Değil", size_hint_y=None, height=50, color=(1,0,0,1))
        self.layout.add(self.status_label)
        
        self.name_input = TextInput(text="Sofor_Sarp", hint_text="Şoför Adı/Tabela", multiline=False, size_hint_y=None, height=50)
        self.layout.add(self.name_input)
        
        self.btn_baglan = Button(text="SİSTEMİ BAŞLAT", size_hint_y=None, height=60, background_color=(0,1,0,1))
        self.btn_baglan.bind(on_press=self.baglanti_tetikle)
        self.layout.add(self.btn_baglan)
        
        self.info_label = Label(text="İş bekleniyor...", halign="center", valign="middle")
        self.info_label.bind(size=self.info_label.setter('text_size'))
        self.layout.add(self.info_label)
        
        if ANDROID_MOD:
            request_permissions([Permission.ACCESS_FINE_LOCATION, Permission.ACCESS_COARSE_LOCATION, Permission.INTERNET])
            
        return self.layout

    def baglanti_tetikle(self, instance):
        if not self.connected:
            threading.Thread(target=self.ArkaPlanWsLoop, daemon=True).start()
            self.btn_baglan.text = "SİSTEM ÇALIŞIYOR"
            self.btn_baglan.disabled = True

    def ArkaPlanWsLoop(self):
        import asyncio
        asyncio.run(self.baglan_ve_dinle())

    async def baglan_ve_dinle(self):
        # NOT: Gerçek testte localhost yerine bilgisayarının ağdaki yerel IP'sini (örn: 192.168.1.X) yazmalısın.
        # Şimdilik standart yerel adres yüklü.
        url = f"ws://127.0.0.1:8000/ws/surucu/{self.name_input.text}"
        try:
            async with websockets.connect(url) as websocket:
                self.ws = websocket
                self.connected = True
                Clock.schedule_once(lambda dt: self.ArayuzGuncelle("Bağlantı Başarılı!", (0,1,0,1)))
                
                # Sabit konum simülasyonu (Test için İstanbul içi sabit konum gönderir)
                Clock.schedule_interval(self.konum_gonder, 4)
                
                while True:
                    mesaj = await websocket.receive()
                    data = json.loads(mesaj)
                    if data.get("is_tipi") == "YENI_CAGRI":
                        lat = data["musteri_lat"]
                        lng = data["musteri_lng"]
                        Clock.schedule_once(lambda dt: self.HaritaTetikle(lat, lng))
        except Exception as e:
            Clock.schedule_once(lambda dt: self.ArayuzGuncelle(f"Bağlantı Koptu: {str(e)}", (1,0,0,1)))
            self.connected = False
            Clock.schedule_once(lambda dt: setattr(self.btn_baglan, 'disabled', False))

    def konum_gonder(self, dt):
        if self.connected and self.ws:
            import asyncio
            payload = json.dumps({"lat": 41.015, "lng": 28.979, "status": "Musait"})
            asyncio.run_coroutine_threadsafe(self.ws.send(payload), asyncio.get_event_loop())

    def ArayuzGuncelle(self, metin, renk):
        self.status_label.text = metin
        self.status_label.color = renk

    def HaritaTetikle(self, lat, lng):
        self.info_label.text = f"YENİ İŞ GELDİ!\nKonum: {lat}, {lng}\nGoogle Haritalar Açılıyor..."
        if ANDROID_MOD:
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            Intent = autoclass('android.content.Intent')
            Uri = autoclass('android.net.Uri')
            
            uri_str = f"google.navigation:q={lat},{lng}"
            intent = Intent(Intent.ACTION_VIEW, Uri.parse(uri_str))
            intent.setPackage("com.google.android.apps.maps")
            currentActivity = PythonActivity.mActivity
            currentActivity.startActivity(intent)

if __name__ == '__main__':
    SoforUygulamasi().run()