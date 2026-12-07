import cv2
from kivy.app import App
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.label import Label
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.behaviors import ButtonBehavior
from kivy.graphics import Color, Rectangle
from kivy.graphics import Color, RoundedRectangle
from kivy.properties import NumericProperty
from kivy.uix.widget import Widget
from kivy.metrics import dp
from kivy.uix.switch import Switch
from kivy.event import EventDispatcher
from kivy.properties import (
    NumericProperty,
    StringProperty,
    DictProperty,
    BooleanProperty
)
from workouts.pushup.pushup_page import PushupPage, ERROR_LABELS
#Connectie met SQL lite. start
import sqlite3
import uuid
import hashlib
import secrets

from pathlib import Path
from datetime import datetime, timezone
from kivy.uix.checkbox import CheckBox

# Locatie van de bestanden bepalen
BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "app.db"
SQL_PATH = BASE_DIR / "schema.sql"


def init_database():

    connection = sqlite3.connect(DB_PATH)

    try:
        # Foreign keys inschakelen
        connection.execute("PRAGMA foreign_keys = ON")

        # SQL-bestand inlezen
        with open(SQL_PATH, "r", encoding="utf-8") as file:
            sql_script = file.read()

        # SQL-code uitvoeren
        connection.executescript(sql_script)

        connection.commit()

        print("Database succesvol geïnitialiseerd!")

    finally:
        connection.close()

#Connectie met SQL lite. end

def hash_password(password):

    salt = secrets.token_bytes(16)

    iterations = 600000

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations
    )

    # Hash, salt en instellingen samen opslaan
    return f"pbkdf2_sha256${iterations}${salt.hex()}${password_hash.hex()}"


class BackButton(ButtonBehavior, FloatLayout):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.size_hint = (None, None)
        self.size = (dp(40), dp(36))
        self.pos_hint = {"x": 0, "y": 0}

        # Button text
        self.label = Label(
            text="<",
            font_size=dp(14),
            color=(0, 0, 0, 1),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, 1),
        )

        self.label.bind(size=self.label.setter("text_size"))
        self.add_widget(self.label)

        # Background
        with self.canvas.before:
            self.bg_color = Color(0.65, 0.65, 0.65, 1)
            self.bg = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[dp(5)]
            )

        self.bind(
            pos=self.update_bg,
            size=self.update_bg,
            state=self.update_bg
        )

        self.update_bg()

    def update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

        if self.state == "down":
            self.bg_color.rgba = (0.5, 0.5, 0.5, 1)
        else:
            self.bg_color.rgba = (0.65, 0.65, 0.65, 1)
        
class OefeningButton(ButtonBehavior, BoxLayout):

    def __init__(self, image_source, title, **kwargs):
        super().__init__(
            orientation="vertical",
            spacing=5,
            padding=8,
            size_hint=(1, None),
            height=150,
            **kwargs
        )

        with self.canvas.before:
            Color(0.35, 0.35, 0.35, 1)
            self.bg = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[8]
            )

        self.bind(pos=self.update_bg, size=self.update_bg)

        # Image at the top
        Foto = Image(
            source=image_source,
            fit_mode="contain",
            size_hint=(1, 0.75)
        )

        # Text underneath
        Naam = Label(
            text=title,
            font_size=20,
            size_hint=(1, 0.25)
        )

        self.add_widget(Foto)
        self.add_widget(Naam)

    def update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

class BadgeButton(ButtonBehavior,BoxLayout):
    def __init__(self, image_source, title, **kwargs):
        super().__init__(
            orientation="vertical",
            spacing=2,
            padding=20,
            size_hint=(None, None),
            height=100,
            **kwargs
        )
        with self.canvas.before:
            Color(0.35, 0.35, 0.35, 1)
            self.bg = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[10]
            )
        self.bind(pos=self.update_bg, size=self.update_bg)

        # Image at the top
        Foto = Image(
            source=image_source,
            fit_mode="contain",
            size_hint=(1, 0.75),
        )

        # Text underneath
        Naam = Label(
            text=title,
            font_size=20,
            size_hint=(1, 0.25)
        )

        self.add_widget(Foto)
        self.add_widget(Naam)
        
    def update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

class BadgeRow(BoxLayout):
    def __init__(self, badge1, badge2, badge3, **kwargs):
            super().__init__(**kwargs)

            layout = BoxLayout(
                orientation='horizontal',
                padding=(0,25,0,25),
                spacing=15
            )

            layout.add_widget(badge1)
            layout.add_widget(badge2)
            layout.add_widget(badge3)

            self.add_widget(layout)

class BadgeProgressBar(Widget):

    progress = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        with self.canvas:
            # Achtergrond van de progressbar
            Color(0.85, 0.85, 0.85, 1)
            self.background = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[dp(3)]
            )

            # Groene voortgang
            Color(0.0, 0.85, 0.25, 1)
            self.foreground = RoundedRectangle(
                pos=self.pos,
                size=(0, self.height),
                radius=[dp(3)]
            )

        self.bind(
            pos=self.update_bar,
            size=self.update_bar,
            progress=self.update_bar
        )

    def update_bar(self, *args):
        self.background.pos = self.pos
        self.background.size = self.size

        # Percentage omzetten naar breedte
        percentage = max(0, min(100, self.progress))

        self.foreground.pos = self.pos
        self.foreground.size = (
            self.width * percentage / 100,
            self.height
        )

class BadgeDescription(BoxLayout):

    def __init__(
        self,
        badge_name="Naam badge",
        description="Badge beschrijving",
        progress=0,
        **kwargs
    ):
        super().__init__(**kwargs)

        self.orientation = 'vertical'
        self.padding = 10
        self.spacing = 5

        with self.canvas.before:
            Color(0.35, 0.35, 0.35, 1)
            self.bg = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[10]
            )

        self.bind(pos=self.update_bg, size=self.update_bg)

        # Naam van de badge
        self.name_label = Label(
            text=f"[b]{badge_name}[/b]",
            markup=True,
            font_size=22,
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(0)
        )
        self.add_widget(self.name_label)

        # Beschrijving van de badge
        self.description_label = Label(
            text=description,
            font_size=12,
            color=(1, 1, 1, 1),
            halign='left',
            valign='top',
            size_hint_y=None,
            height=110
        )
        self.description_label.bind(
            width=lambda instance, width:
                setattr(instance, 'text_size', (width, None))
        )
        self.add_widget(self.description_label)

        # Percentage labels
        percentage_layout = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=20
        )

        percentage_layout.add_widget(Label(
            text="0%",
            color=(1, 1, 1, 1),
            halign='left',
            font_size=11
        ))

        percentage_layout.add_widget(Label(
            text="100%",
            color=(1, 1, 1, 1),
            halign='right',
            font_size=11
        ))

        self.add_widget(percentage_layout)

        # Progressbar
        self.progress_bar = BadgeProgressBar(
            progress=progress,
            size_hint_y=None,
            height=8
        )

        self.add_widget(self.progress_bar)

    def update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

    # Deze functie wordt aangeroepen wanneer je op een badge klikt
    def update_badge(self, badge_name, description, progress):

        self.name_label.text = f"[b]{badge_name}[/b]"
        self.description_label.text = description

        self.progress_bar.progress = max(0, min(100, progress))

class Section(BoxLayout):
    def __init__(self, bg_color=(1, 1, 1, 1), **kwargs):
        super().__init__(**kwargs)

        with self.canvas.before:
            Color(*bg_color)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)

        self.bind(pos=self.update_rect, size=self.update_rect)

    def update_rect(self, *args):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size


class StartPage(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        layout = BoxLayout(
            orientation='vertical',
            padding=80,
            spacing=30
        )

        TitleText = Label(
            text="FORMA",
            font_size=30,
            pos_hint={"center_x": 0.5}
        )

        CreateAccountButton = Button(
            text="Maak account",
            size_hint=(None, None),
            size=(350, 100),
            pos_hint={"center_x": 0.5}
        )
        LoginButton = Button(
            text="Login",
            size_hint=(None, None),
            size=(350, 100),
            pos_hint={"center_x": 0.5}
        )
        GuestButton = Button(
            text="Begin als gast",
            size_hint=(None, None),
            size=(350, 100),
            pos_hint={"center_x": 0.5}
        )

        CreateAccountButton.bind(on_press=self.GoToCreateAccountPage)
        LoginButton.bind(on_press=self.GoToLogin)
        GuestButton.bind(on_press=self.GoToMain)
        
        layout.add_widget(TitleText)
        layout.add_widget(CreateAccountButton)
        layout.add_widget(LoginButton)
        layout.add_widget(GuestButton)

        self.add_widget(layout)


    def GoToCreateAccountPage(self, instance):
        self.manager.current = "create"
    def GoToLogin(self, instance):
        self.manager.current = "login"
    def GoToMain(self, instance):
        self.manager.current = "main"

class CreateAccountPage(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        root_layout = FloatLayout(size_hint=(1, 1))

        layout = BoxLayout(
            orientation='vertical',
            padding=40,
            spacing=15
        )

        TopText = Label(
            text="Maak account aan",
            font_size=30
        )

        UserNameText = Label(
            text="Gebruikersnaam",
            font_size=20
        )

        self.UserNameInput = TextInput(
            hint_text="Voer hier jouw gebruikersnaam in",
            multiline=False
        )

        PasswordText = Label(
            text="Wachtwoord",
            font_size=20
        )

        self.PasswordInput = TextInput(
            hint_text="Voer hier jouw wachtwoord in",
            multiline=False,
            password=True
        )

        # Controleren of gebruiker jonger is dan 16
        AgeLayout = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=40
        )

        AgeText = Label(
            text="Ik ben jonger dan 16"
        )

        self.Under16Input = CheckBox(
            active=False
        )

        AgeLayout.add_widget(AgeText)
        AgeLayout.add_widget(self.Under16Input)

        CreateAccountButton = Button(
            text="Maak account aan",
            size_hint=(None, None),
            size=(350, 100),
            pos_hint={"center_x": 0.5}
        )

        self.message = Label(
            text="",
            font_size=16
        )

        CreateAccountButton.bind(
            on_press=self.CreateAccount
        )

        layout.add_widget(TopText)
        layout.add_widget(UserNameText)
        layout.add_widget(self.UserNameInput)
        layout.add_widget(PasswordText)
        layout.add_widget(self.PasswordInput)
        layout.add_widget(AgeLayout)
        layout.add_widget(CreateAccountButton)
        layout.add_widget(self.message)

        # Terugknop
        terug = BackButton()
        terug.pos_hint = {"x": 0.03, "top": 0.98}
        terug.bind(on_press=self.goBack)

        root_layout.add_widget(layout)
        root_layout.add_widget(terug)

        self.add_widget(root_layout)

    def CreateAccount(self, instance):

        # Gegevens ophalen uit Kivy
        UserName = self.UserNameInput.text.strip()
        Password = self.PasswordInput.text

        Under16 = 1 if self.Under16Input.active else 0

        # Controleren of alles ingevuld is
        if not UserName or not Password:
            self.message.text = "Vul alle velden in!"
            return

        if len(Password) < 8:
            self.message.text = "Wachtwoord moet minimaal 8 tekens bevatten!"
            return

        # Uniek accountnummer genereren
        AccountCode = str(uuid.uuid4())

        # Datum en tijd ophalen
        CreatedAt = datetime.now(timezone.utc).isoformat(
            timespec="seconds"
        )

        # Wachtwoord hashen
        PasswordHash = hash_password(Password)

        # Verbinding maken met SQLite
        connection = sqlite3.connect(DB_PATH)

        try:

            connection.execute("PRAGMA foreign_keys = ON")

            connection.execute("""
                INSERT INTO gebruiker (
                    account_code,
                    gebruikersnaam,
                    wachtwoord_hash,
                    onder_16,
                    aangemaakt_op
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                AccountCode,
                UserName,
                PasswordHash,
                Under16,
                CreatedAt
            ))

            connection.commit()

            self.message.text = "Account succesvol aangemaakt!"

            # Invoervelden leegmaken
            self.UserNameInput.text = ""
            self.PasswordInput.text = ""

        except sqlite3.IntegrityError:

            connection.rollback()

            self.message.text = "Deze gebruikersnaam bestaat al!"

        except sqlite3.Error as error:

            connection.rollback()

            print("Database error:", error)

            self.message.text = "Er is iets misgegaan bij het opslaan!"

        finally:
            connection.close()

    def goBack(self, instance):
        self.manager.current = "start"

class LoginPage(Screen):
    def __init__(self, **kwargs):
            super().__init__(**kwargs)
    
            root_layout = FloatLayout(size_hint=(1, 1))
    
            layout = BoxLayout(
                orientation='vertical',
                padding=(50,70,50,70),
                spacing=20
            )
            TopText = Label(
                text="Inloggen",
                font_size=30
            )

            UserNameText = Label(
                text="Gebruikersnaam",
                font_size=20
            )
            
            self.UserNameInput = TextInput(
                hint_text="Voer hier jouw gebruikersnaam in",
                multiline=False
            )
            
            PasswordText = Label(
                text="Wachtwoord",
                font_size=20
            )
            
            self.PasswordInput = TextInput(
                hint_text="Voer hier jouw wachtwoord in",
                multiline=False,
                password=True
            )

            LoginButton = Button(
                text="Log in",
                size_hint=(None, None),
                size=(350, 100),
                pos_hint={"center_x": 0.5}
            )

            LoginButton.bind(on_press=self.Login)

            layout.add_widget(TopText)
            layout.add_widget(UserNameText)
            layout.add_widget(self.UserNameInput)
            layout.add_widget(PasswordText)
            layout.add_widget(self.PasswordInput)
            layout.add_widget(LoginButton)

            # Terugknop
            terug = BackButton()
            terug.pos_hint = {"x": 0.03, "top": 0.98}
            terug.bind(on_press=self.goBack)
            
            root_layout.add_widget(layout)
            root_layout.add_widget(terug)
            
            self.add_widget(root_layout)

    def Login(self,instance):
        print(self.UserNameInput.text)
        print(self.PasswordInput.text)
    def goBack(self, instance):
        self.manager.current = "start"

class MainPage(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        layout = BoxLayout(
            orientation='vertical',
            padding=80,
            spacing=30
        )

        WelkomText = Label(
            text="Welkom!",
            font_size=30,
            pos_hint={"center_x": 0.5}
        )

        StartButton = Button(
            text = "Start",
            size_hint = (None, None),
            size = (350,100),
            pos_hint={
                "center_x": 0.5
            }
        )
        BadgesButton = Button(
            text = "Badges",
            size_hint = (None, None),
            size = (350,100),
            pos_hint={
                "center_x": 0.5
            }
        )

        SettingsButton = Button(
            text = "Instellingen",
            size_hint = (None, None),
            size = (350,100),
            pos_hint={
                "center_x": 0.5
            }
        )

        layout.add_widget(WelkomText)
        layout.add_widget(StartButton)
        layout.add_widget(BadgesButton)
        layout.add_widget(SettingsButton)
        self.add_widget(layout)
        
        StartButton.bind(on_press=self.GoToSelect)
        BadgesButton.bind(on_press=self.GoToBadges)
        SettingsButton.bind(on_press=self.GoToSettings)

    def GoToSelect(self, instance):
        self.manager.current = "select"
    def GoToBadges(self, instance):
         self.manager.current = "badge"
    def GoToSettings(self,instance):
        self.manager.current = "settings"

class SelectPage(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        root_layout = FloatLayout(size_hint=(1, 1))

        layout = BoxLayout(
            orientation='vertical',
            padding=80,
            spacing=30
        )

        SelectText = Label(
            text="Selecteer een oefening",
            font_size=30,
            pos_hint={"center_x": 0.5}
        )
        Oefening1 = OefeningButton(
            image_source="Images/Pushup.png",
            title="Push up"
        )
        Oefening2 = OefeningButton(
            image_source="Images/Test.jpg",
            title="Oefening 2 naam"
        )
        Oefening3 = OefeningButton(
            image_source="Images/Test.jpg",
            title="oefening 3 naam"
        )

        Oefening1.bind(on_press=self.Oefening1)
        Oefening2.bind(on_press=self.Oefening2)
        Oefening3.bind(on_press=self.Oefening3)

        layout.add_widget(SelectText)
        layout.add_widget(Oefening1)
        layout.add_widget(Oefening2)
        layout.add_widget(Oefening3)

        # Terugknop linksboven plaatsen
        terug = BackButton()
        terug.pos_hint = {"x": 0.03, "top": 0.98}
        terug.bind(on_press=self.goBack)

        root_layout.add_widget(layout)
        root_layout.add_widget(terug)
        self.add_widget(root_layout)

    def Oefening1(self, instance):
        Window.maximize()
        self.manager.current = "train"

    def Oefening2(self, instance):
        self.manager.current = "train"

    def Oefening3(self, instance):
        self.manager.current = "train"

    def goBack(self, instance):
        self.manager.current = "main"
PUNTEN = {
    "correct": 20,
    "incorrect": 0,
    "bonus": 5
}

STREAK_START = 3


class Sessie(EventDispatcher):

    goedgekeurd = NumericProperty(0)
    feedback = NumericProperty(0)
    doel = NumericProperty(20)
    punten = NumericProperty(0)
    streak = NumericProperty(0)

    laatste_fout = StringProperty("")
    fouten = DictProperty({})
    klaar = BooleanProperty(False)

    def herhaling(self, uitkomst, fout=None):

        if self.klaar:
            return

        if self.goedgekeurd >= self.doel:
            return

        if uitkomst == "correct":

            self.goedgekeurd += 1
            self.streak += 1

            punten = PUNTEN["correct"]

            if self.streak >= STREAK_START:
                punten += PUNTEN["bonus"]

            self.punten += punten

            if self.goedgekeurd >= self.doel:
                self.klaar = True

        elif uitkomst == "incorrect":

            self.feedback += 1
            self.streak = 0

            if fout is not None:
                self.laatste_fout = fout

                self.fouten[fout] = (
                    self.fouten.get(fout, 0) + 1
                )

class TrainingPage(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.sessie = Sessie()

        self.pushup_page = None

        # Hoofdscherm
        self.stack = FloatLayout()

        self.top_section = Section(
            bg_color=(0.15, 0.15, 0.2, 1),
            size_hint=(1, 1),
            pos_hint={"x": 0, "y": 0},
            orientation="vertical",
            padding=(0, 0, 0, dp(72))
        )

        self.stack.add_widget(self.top_section)

        # Onderste balk
        self.bottom_section = Section(
            bg_color=(0, 0, 0, 0.3),
            size_hint=(1, None),
            height=dp(72),
            pos_hint={"x": 0, "y": 0}
        )

        self.stack.add_widget(self.bottom_section)

        # Terugknop
        self.back_button = Button(
            text="Back",
            size_hint=(None, None),
            size=(dp(60), dp(35)),
            pos_hint={"x": 0.01, "top": 0.98}
        )

        self.back_button.bind(
            on_press=self.go_Back
        )

        self.stack.add_widget(self.back_button)

        self.add_widget(self.stack)

        # Progressbar
        self.bottom_container = FloatLayout()

        self.bottom_section.add_widget(
            self.bottom_container
        )

        self.progress_bar_grey = Section(
            bg_color=(0.827, 0.855, 0.851, 1),
            size_hint=(0.4, 0.2),
            pos_hint={
                "center_y": 0.5,
                "center_x": 0.25
            },
            orientation="horizontal"
        )

        self.progress_bar_green = Section(
            bg_color=(0.1, 0.6, 0.1, 1),
            size_hint=(None, 1),
            width=0
        )

        self.progress_bar_grey.add_widget(
            self.progress_bar_green
        )

        self.progress_bar_counter = Label(
            size_hint=(0.15, 0.2),
            pos_hint={
                "center_y": 0.5,
                "center_x": 0.50
            }
        )

        self.exorcise_counter = Label(
            size_hint=(0.15, 0.2),
            pos_hint={
                "center_y": 0.5,
                "center_x": 0.7
            }
        )

        self.point_counter = Label(
            size_hint=(0.15, 0.2),
            pos_hint={
                "center_y": 0.5,
                "center_x": 0.9
            }
        )

        self.bottom_container.add_widget(
            self.progress_bar_grey
        )

        self.bottom_container.add_widget(
            self.progress_bar_counter
        )

        self.bottom_container.add_widget(
            self.exorcise_counter
        )

        self.bottom_container.add_widget(
            self.point_counter
        )

        # Updates koppelen
        self.sessie.bind(
            goedgekeurd=self.update_counter,
            doel=self.update_counter,
            punten=self.update_points
        )

        self.sessie.bind(
            goedgekeurd=self.update_bar,
            doel=self.update_bar
        )

        self.sessie.bind(
            klaar=self.show_summary
        )

        self.progress_bar_grey.bind(
            width=self.update_bar
        )

        self.update_counter()
        self.update_points()
        self.update_bar()

        # Pushup tracker aanmaken
        self.start_pushup_page()

    def start_pushup_page(self):

        self.pushup_page = PushupPage()

        self.pushup_page.sessie = self.sessie

        self.top_section.add_widget(
            self.pushup_page
        )

    def update_bar(self, *args):

        s = self.sessie

        voortgang = (
            min(1, s.goedgekeurd / s.doel)
            if s.doel else 0
        )

        self.progress_bar_green.width = (
            self.progress_bar_grey.width * voortgang
        )

        self.progress_bar_counter.text = (
            f"{int(voortgang * 100)}%"
        )

    def update_counter(self, *args):

        s = self.sessie

        self.exorcise_counter.text = (
            f"{s.goedgekeurd}/{s.doel}"
        )

    def update_points(self, *args):

        self.point_counter.text = (
            f"{self.sessie.punten} pt"
        )

    def show_summary(self, instance, waarde):
        if not waarde:
            return

        s = self.sessie

        self.pushup_page.stop_camera()
        self.top_section.clear_widgets()
        self.bottom_section.opacity = 0

        totaal = s.goedgekeurd + s.feedback
        nauwkeurigheid = int(s.goedgekeurd / totaal * 100) if totaal else 0
        aantal_feedback = sum(s.fouten.values())

        if s.fouten:
            regels = [
                f"{aantal}x  {ERROR_LABELS.get(code, code)}"
                for code, aantal in sorted(
                    s.fouten.items(), key=lambda item: item[1], reverse=True
                )
            ]
            fouten_tekst = f"Feedback gekregen: {aantal_feedback}x\n" + "\n".join(regels)
        else:
            fouten_tekst = "Geen feedback nodig, goed gedaan!"

        h = self.height

        eind = BoxLayout(orientation="vertical", padding=20, spacing=10)

        eind.add_widget(Label(text="Training voltooid!", font_size=h * 0.07, size_hint=(1, 0.2)))
        eind.add_widget(Label(text=f"+{s.punten} XP", font_size=h * 0.1, size_hint=(1, 0.2)))
        eind.add_widget(Label(
            text=f"Correct: {s.goedgekeurd} van {totaal} ({nauwkeurigheid}%)",
            font_size=h * 0.045,
            size_hint=(1, 0.1)
        ))
        eind.add_widget(Label(text=fouten_tekst, font_size=h * 0.045, size_hint=(1, 0.3)))

        knop = Button(text="Opnieuw trainen", size_hint=(1, 0.15))
        knop.bind(on_press=self.nieuwe_training)
        eind.add_widget(knop)

        self.top_section.add_widget(eind)

    def go_Back(self, instance):
        self.manager.current = "select"

    def nieuwe_training(self, *args):

        if self.pushup_page is not None:
            self.pushup_page.stop_camera()

        self.sessie = Sessie()

        self.sessie.bind(
            goedgekeurd=self.update_counter,
            doel=self.update_counter,
            punten=self.update_points
        )

        self.sessie.bind(
            goedgekeurd=self.update_bar,
            doel=self.update_bar
        )

        self.sessie.bind(
            klaar=self.show_summary
        )

        self.top_section.clear_widgets()

        self.start_pushup_page()

        self.update_counter()
        self.update_points()
        self.update_bar()
        self.bottom_section.opacity = 1

    def on_leave(self, *args):
        self.nieuwe_training()
        Window.restore()
        Window.size = (300, 600)


class BadgesPage(Screen):
    """Eenvoudige badgepagina; de bestaande badge-widgets kunnen hier later in."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        layout = BoxLayout(
            orientation="vertical",
            padding=dp(30),
            spacing=dp(20)
        )

        title = Label(
            text="Badges",
            font_size=30,
            pos_hint={"center_x": 0.5}
        )

        # Badge 1
        badge1 = BadgeButton(
            image_source="Images/Test.jpg",
            title="Test",
            pos_hint={"center_x": 0.5}
        )

        badge1.badge_name = "Eerste stappen"
        badge1.badge_description = "Je hebt je eerste stappen gezet!"
        badge1.badge_percentage = 80

        # Badge 2
        badge2 = BadgeButton(
            image_source="Images/Test.jpg",
            title="Test",
            pos_hint={"center_x": 0.5}
        )

        badge2.badge_name = "Verzamelaar"
        badge2.badge_description = "Verzamel 50 verschillende badges."
        badge2.badge_percentage = 40

        # Badge 3
        badge3 = BadgeButton(
            image_source="Images/Test.jpg",
            title="Test",
            pos_hint={"center_x": 0.5},
        )

        badge3.badge_name = "Expert"
        badge3.badge_description = "Voltooi alle beschikbare opdrachten."
        badge3.badge_percentage = 100

        # Koppel de buttons aan de click-functie
        badge1.bind(on_release=self.Buttonclick)
        badge2.bind(on_release=self.Buttonclick)
        badge3.bind(on_release=self.Buttonclick)

        # Badge row
        badgeRow1 = BadgeRow(
            badge1=badge1,
            badge2=badge2,
            badge3=badge3
        )
        # Placeholder totdat de badgegegevens aan de database gekoppeld zijn.
        description = Label(
            text="Hier komen de behaalde badges te staan.",
            halign="center",
            valign="middle"
        )

        # Eenmalig de beschrijving aanmaken
        self.Badgedescriptie = BadgeDescription(
            badge_name="Selecteer een badge",
            description="Klik op een badge om de beschrijving te bekijken.",
            progress=0
        )

        back_button = Button(
            text="Terug",
            size_hint_y=None,
            height=dp(45)
        )
        back_button.bind(on_release=self.goBack)

        
        layout.add_widget(title)
        layout.add_widget(badgeRow1)
        layout.add_widget(self.Badgedescriptie)
        layout.add_widget(back_button)
        self.add_widget(layout)

    def goBack(self, instance):
        self.manager.current = "main"

    # Wordt uitgevoerd wanneer een badge wordt aangeklikt
    def Buttonclick(self, badge_button):

        self.Badgedescriptie.update_badge(
            badge_name=badge_button.badge_name,
            description=badge_button.badge_description,
            progress=badge_button.badge_percentage
        )


class SettingsPage(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        root_layout = FloatLayout()
        layout = BoxLayout(
            orientation="vertical",
            padding=dp(30),
            spacing=dp(15)
        )

        title = Label(
            text="[b]Instellingen[/b]",
            markup=True,
            font_size=dp(27),
            size_hint_y=None,
            height=dp(45)
        )
        layout.add_widget(title)

        feedback_title = Label(
            text="[b]Feedback[/b]",
            markup=True,
            font_size=dp(18),
            size_hint_y=None,
            height=dp(30)
        )
        layout.add_widget(feedback_title)

        audio_layout = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(40)
        )
        audio_layout.add_widget(Label(text="Audio"))
        self.audio_switch = Switch(
            active=False,
            size_hint=(None, None),
            size=(dp(50), dp(30))
        )
        audio_layout.add_widget(self.audio_switch)
        layout.add_widget(audio_layout)

        text_layout = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(40)
        )
        text_layout.add_widget(Label(text="Tekst"))
        self.text_switch = Switch(
            active=False,
            size_hint=(None, None),
            size=(dp(50), dp(30))
        )
        text_layout.add_widget(self.text_switch)
        layout.add_widget(text_layout)

        # Duw de actieknoppen naar de onderkant van de pagina.
        layout.add_widget(Widget())

        logout_button = Button(
            text="Uitloggen",
            size_hint_y=None,
            height=dp(40)
        )
        logout_button.bind(on_release=self.logout)
        layout.add_widget(logout_button)

        reset_button = Button(
            text="Progressie resetten",
            size_hint_y=None,
            height=dp(40)
        )
        reset_button.bind(on_release=self.reset_progress)
        layout.add_widget(reset_button)

        delete_button = Button(
            text="Account verwijderen",
            size_hint_y=None,
            height=dp(40)
        )
        delete_button.bind(on_release=self.delete_account)
        layout.add_widget(delete_button)

        back_button = BackButton()
        back_button.pos_hint = {"x": 0.03, "top": 0.98}
        back_button.bind(on_press=self.goBack)

        root_layout.add_widget(layout)
        root_layout.add_widget(back_button)
        self.add_widget(root_layout)

    def logout(self, instance):
        print("Log out")

    def reset_progress(self, instance):
        print("Reset progress")

    def delete_account(self, instance):
        print("Delete account")

    def goBack(self, instance):
        self.manager.current = "main"


class Myapp(App):
    def build(self):
        self.title = "App"

        Window.size = (300, 600)

        init_database()

        manager = ScreenManager()

        manager.add_widget(MainPage(name="main"))
        manager.add_widget(SelectPage(name="select"))
        manager.add_widget(TrainingPage(name="train"))
        manager.add_widget(BadgesPage(name="badge"))
        manager.add_widget(SettingsPage(name="settings"))
        manager.add_widget(CreateAccountPage(name="create"))
        manager.add_widget(LoginPage(name="login"))
        manager.add_widget(StartPage(name="start"))

        manager.current = "start"

        return manager

Myapp().run()
