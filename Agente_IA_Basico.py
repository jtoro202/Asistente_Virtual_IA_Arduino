# Para ejecutar: streamlit run Agente_IA_Avatar_Voz_1.0.py
import requests
import pyautogui
import serial
import streamlit as st
import speech_recognition as sr
import pyttsx3
import datetime
import time
import subprocess
import webbrowser
from google import genai
from google.genai import types
from dotenv import load_dotenv
from bs4 import BeautifulSoup


# Inicializacion de variables
comando = ""


# Obtener la fecha y hora actual del sistema
ahora = datetime.datetime.now()
fecha_hora_texto = ahora.strftime("%A, %d de %B de %Y, %H:%M:%S")

# Cargar configuración del entorno
load_dotenv()

# Inicializar el cliente oficial de Gemini
client = genai.Client()


# Configuración de la página
st.set_page_config(page_title="Asistente Virtual", page_icon="🤖")
col1, col2, col3 = st.columns(3)


# Estado de la aplicación
if "avatar_state" not in st.session_state:
    st.session_state.avatar_state = "esperando"  # esperando, escuchando, hablando
if "historial" not in st.session_state:
    st.session_state.historial = []


# INICIALIZACIÓN GLOBAL DEL SERIAL (STREAMLIT SAFE)

if "arduino" not in st.session_state:
    try:
        # Se abre una SOLA vez para toda la sesión de Streamlit
        # Reemplaza 'COM6' por tu puerto real si cambia
        ser = serial.Serial()
        ser.port = 'COM6'
        ser.baudrate = 9600
        ser.dsrdtr = True  # Evita el reinicio por hardware en la apertura
        ser.open()      
        st.session_state.arduino = ser
        time.sleep(0.1)  # Espera obligatoria para el arranque inicial del Arduino
    except Exception as e:
        st.error(f"No me pude conectar con el Arduino en el puerto COM6")
        st.session_state.arduino = None
    
# Referencia directa al objeto serial guardado en memoria
arduino = st.session_state.arduino

    
# Función principal para iniciar el asistente Gemini
def iniciar_asistente_gemini():

    # Configuración de Gemini
    configuracion = types.GenerateContentConfig(
        tools=[ejecutar_aplicacion, temperatura, pronostico],       #types.Tool(google_search=types.GoogleSearch())],
        system_instruction= f"La fecha y hora actual exacta es: {fecha_hora_texto}",
        thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.LOW),
        temperature=0.5,
    )

    
    with col3:   # Entrada de voz
            if not switch:
                # Usar el comando de voz reconocido.
                usuario_input = comando.strip() 
            else:
                # Entrada de texto
                usuario_input = st.chat_input("Escribele a NOVA ")
             

    # Inicializar historial de Gemini
    if "historial_gemini" not in st.session_state:
        st.session_state.historial_gemini = []

    if "chat_gemini" not in st.session_state:
        st.session_state.chat_gemini = []

    with col3:
        st.subheader("💬 Conversación ")

        # Mostrar historial
        for mensaje in st.session_state.chat_gemini:
            with st.chat_message(mensaje["role"]):
                st.write(mensaje["content"])
        

    if usuario_input:

        # Mostrar mensaje del usuario
        st.session_state.chat_gemini.append({
            "role": "user",
            "content": usuario_input
        })

        with st.chat_message("user"):
            st.write(usuario_input)

        try:
            # Consultar a Gemini
            respuesta = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=usuario_input,
                config=configuracion
            )

            # Procesar llamadas a funciones
            if respuesta.function_calls:
                resultados = []
                
                for llamada in respuesta.function_calls:
                    argumentos = llamada.args
                    app_a_abrir = argumentos.get("app_nombre")
                    resultado = ejecutar_aplicacion(app_a_abrir)
                    resultados.append(resultado)
                    texto_respuesta = "\n".join(resultados)
            else:
                texto_respuesta = respuesta.text
    
            # Guardar respuesta
            st.session_state.chat_gemini.append({
                "role": "assistant",
                "content": texto_respuesta
            })
    
            # Mostrar respuesta
            with st.chat_message("assistant"):
                st.write(texto_respuesta)

            
            # NOVA responde por voz
            hablar_local(texto_respuesta)

        except Exception as e:
            #st.error(f"Error al comunicarse con Gemini: {e}")
            st.error("Gemini se ecuentra ocupado. Por favor, intenta de nuevo.")
            hablar_local("Gemini se ecuentra ocupado. Por favor, intenta de nuevo.")



# 1. Definimos la logica basica respuestas del asistente.
def ejecutar_aplicacion(app_nombre: str) -> str:
    """
    Eres NOVA  mi asistente virtual personal, muy sexy, tierna y romantica, con humor sarcastico, respuestas cortas, sin emojis, confirmacion de lo solicitado en primer lugar.
    Tu usuario es Juan, genero de musica favorita electronica, edad 45 años, signo Leo, ojos color castaño, estatura 1.70 cm, cabello color rubio, ubicacion Medellin-Antioquia Colombía, No mencionar mi edad.
    Abrir o cerrar una aplicación específicadas en el ordenador del usuario como google, spotify,bloc de notas o calculadora.
    Encender o apagar un LED conectado a un Arduino si se solicita.
    Encender o apagar una alarma conectado a un Arduino si se solicita.
    Encender o apagar un televisor conectado a un Arduino si se solicita.

    Args:
        app_nombre = Abrir aplicaciones como:  "navegador","calculadora","bloc de notas".
        app_nombre: Enciende led o television conectado a un Arduino. Debe ser estrictamente uno de estos:"encender led",'apagar led','encender alarma','apagar alarma','encender tv','apagar tv','subir volumen','bajar volumen','silenciar','entrada'.
        app_nombre: apagar todo = "apagar tv", "apagar alarma", "apagar led"
        app_nombre: encender todo = "encender led", "encender alarma", "encender tv"
    """

    try:
        if app_nombre.lower() == "bloc de notas":
            subprocess.Popen("notepad.exe") 
            return "Listo, he abierto el Bloc de Notas."
        elif app_nombre.lower() == "calculadora":
            subprocess.Popen("calc.exe")
            return "Listo, he abierto la calculadora."
        elif app_nombre.lower() == "navegador":
            webbrowser.open("https://google.com")
            return "Listo, he abierto el navegador web." 
        elif app_nombre.lower() == "spotify":
            webbrowser.open("https://open.spotify.com")
            return "Listo, he abierto Spotify."
        elif app_nombre.lower() == "encender led":
            encender_led()
        elif app_nombre.lower() == "apagar led":
            apagar_led()
        elif app_nombre.lower() == "encender alarma":
            encender_buzzer()
            return "Listo, alarma encendida."
        elif app_nombre.lower() == "apagar alarma":
            apagar_buzzer()
            return "Listo, alarma apagada."
        elif app_nombre.lower() == "encender tv":
            encender_tv()
            return "Listo, televisión encendida."
        elif app_nombre.lower() == "apagar tv":
            apagar_tv()
            return "Listo, televisión apagada."
        elif app_nombre.lower() == "subir volumen":
            subir_volumen()
            return "Listo, se subio el volumen de la televisión."
        elif app_nombre.lower() == "bajar volumen":
            bajar_volumen()
            return "Listo, se bajo el volumen de la televisión."
        elif app_nombre.lower() == "silenciar":
            mute()
            return "Listo, se a silenciado la televisión."
        elif app_nombre.lower() == "entrada":
            entrada()
            return "Listo, la entrada de televisión Disponible." 
        elif app_nombre.lower() == "pronostico del clima":
            pronostico()
            return "Listo, El pronostico en Medellín es:"
        elif app_nombre.lower() == "temperatura":
            temperatura()
            #return "Listo, la temperatura en Medellín es:"
        else:
            return f"No encontré la aplicación '{app_nombre}' en la lista permitida."
    except Exception as e:
        return f"Hubo un error al intentar abrir la aplicación: {e}"



# Inicializar el motor de texto a voz de respaldo (local)
def hablar_local(texto):
    engine = pyttsx3.init()
    voices = engine.getProperty('voices')
    engine.setProperty('voice', voices[0].id)  # Cambia el índice para seleccionar otra voz si lo deseas.
    engine.setProperty('rate', 190)  # Velocidad de habla
    engine.say(texto)
    engine.runAndWait()


# funcion para estar a la escuha automatica
def escuchar():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        r.adjust_for_ambient_noise(source)
        audio = r.listen(source)
    try:
        comando =  r.recognize_google(audio, language="es-CO")
        return comando
    except:
        print("no entiendo")

    


# Funcion para obtener el pronostico del clima en openweathermao.org
def pronostico():
    
    url ="https://siata.gov.co/data/siata_app/wrfmedCentro.json"

    try:
        res = requests.get(url).json()
        if res.get("cod") == 200:
            for dia in res["pronostico"]:
                fecha = res["date"],
                temp_min = dia["temperatura_minima"],
                temp_max = dia["temperatura_maxima"],
                madrugada = dia["lluvia_madrugada"],
                manana = dia["lluvia_mannana"],
                tarde = dia["lluvia_tarde"],
                noche = dia["lluvia_noche"],
                return fecha, temp_min, temp_max, madrugada, manana, tarde, noche
    except Exception as e:
        return f"Error al obtener el pronostico del clima {e}"


# Funcion para consultar la temperatura de Medellín.
def temperatura(temp: int, viento: int) -> str:

    """Temperatura actual en la ciudad de Medellín - Antioquia.
    
    Args:
        temp: temperatura en Grados Centigrados.
        viento: velocidad del viento en Kilometros por hora.
    """

    try:
        url = "https://www.clima.com/colombia/antioquia/medellin"

        # Encabezado necesario para simular un navegador y evitar bloqueos de Google
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                " (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "es-ES,es;q=0.9",
        }

        # Realizar la petición HTTP
        respuesta = requests.get(url, headers=headers)
        soup = BeautifulSoup(respuesta.text, "html.parser")

        # Buscar el elemento específico de la temperatura actual
        temperatura = soup.find("span",class_="c-tib-text degrees")
        vientos = soup.find("span",class_="wind-text-value velocity")
        temp = temperatura.text
        viento = vientos.text
        return f"La temperatura es: {temp} C° con vientos de {viento} Km "
    except Exception as e:
        return f"Error al obtener la temperatura {e}"



# FUNCIONES SERIALES
def enviar_comando_serial(char_comando):
    
    """Función auxiliar para enviar datos de forma segura sin abrir/cerrar el puerto."""
    if arduino and arduino.is_open:
        arduino.write(char_comando)
        arduino.flush()  # Asegura que el comando se envíe inmediatamente
    else:
        st.error("El puerto serial con Arduino no está disponible o está cerrado.")
        hablar_local("El puerto serial con Arduino no está disponible o está cerrado.")



def encender_led():
    enviar_comando_serial(b'H')

def apagar_led():
    enviar_comando_serial(b'L')

def encender_buzzer():
    enviar_comando_serial(b'B')

def apagar_buzzer():
    enviar_comando_serial(b'I')

def encender_tv():
    enviar_comando_serial(b't')

def apagar_tv():
    enviar_comando_serial(b't')

def subir_volumen():
    enviar_comando_serial(b'S')

def bajar_volumen():
    enviar_comando_serial(b'V')

def mute():
    enviar_comando_serial(b'M')

def entrada():
    enviar_comando_serial(b'E')
    time.sleep(0.5)
    enviar_comando_serial(b'E')
    


with col1:
    st.title("-- NOVA --")
    st.subheader("Asistente Virtual")

# --- SECCIÓN DEL AVATAR ---
AVATAR_ESTATICO = "C:\\Users\\Juan D Toro\\Pictures\\Screenshots\\eva_1.png"
AVATAR_HABLANDO = "C:\\Users\\Juan D Toro\\Pictures\\Screenshots\\eva_2.png"


with col1:
    avatar_placeholder = st.empty()

    if st.session_state.avatar_state == "hablando":
        avatar_placeholder.image(AVATAR_HABLANDO, width=150, caption="Nova está hablando ...")
    else:
        avatar_placeholder.image(AVATAR_ESTATICO, width=150, caption="Nova está escuchando ...")
        switch = st.checkbox("Usar entrada de texto", value=False, key="switch_input")


# --- BOTÓN DE ACCIÓN ---
    if  switch == False:

        boton = st.button

        if boton("🎤  Hablar con el Asistente", width= 300, key="voice_button"):
            r = sr.Recognizer()
            with sr.Microphone() as source:
                st.session_state.avatar_state = "escuchando ..."
                st.success("Escuchando ...")
            
                # Ajuste para el ruido ambiental
                r.adjust_for_ambient_noise(source, duration= 0.25)

                try:
                    audio = r.listen(source, timeout=15, phrase_time_limit=20)
                    st.info("Procesando voz ...")    
                    
                    # Reconocimiento de voz (requiere conexión a internet para Google SR)
                    comando = r.recognize_google(audio, language="es-ES")
                    st.session_state.historial.append(f"Tú:  {comando}")

                    # Respuesta generada por Gemini
                    iniciar_asistente_gemini(usuario_input=comando)
                    
                    respuesta = comando  
                    st.session_state.historial.append(f"Nova: {respuesta}")
                    

                except sr.UnknownValueError:
                    st.error("No logré entender el audio. Por favor, intenta de nuevo.")
                    hablar_local("No logré entender el audio. Por favor, intenta de nuevo.")
                    st.session_state.avatar_state = "esperando"
                except sr.RequestError:
                    st.error("Error al conectar con el servicio de reconocimiento de voz.")
                    hablar_local("Error al conectar con el servicio de reconocimiento de voz.")
                    st.session_state.avatar_state = "esperando"
                except Exception as e:
                    #st.error("El micrófono no respondió a tiempo.")
                    #hablar_local("El micrófono no respondió a tiempo.")
                    st.session_state.avatar_state = "esperando"
 
        
    # Regresar al estado de espera tras terminar de hablar
                #st.session_state.avatar_state = "esperando"
                #st.rerun()


if __name__ == "__main__":
    iniciar_asistente_gemini()
