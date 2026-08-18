import os
import time
import json
import pandas as pd
from google import genai
from google.genai import types
from dotenv import load_dotenv

# 1. Cargar la API Key desde el archivo .env
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("No se encontró la API Key. Verifica tu archivo .env")

# 2. Inicializar el NUEVO cliente de GenAI
client = genai.Client(api_key=api_key)

# 3. Utilizar uno de los modelos disponibles en tu diagnóstico
MODEL_ID = 'gemini-2.5-flash'

def procesar_juegos(archivo_entrada, archivo_salida):
    df = pd.read_excel(archivo_entrada)
    
    df["Resumen del Argumento"] = ""
    df["Calificación en IMDB"] = ""
    
    print(f"Iniciando procesamiento de {len(df)} registros usando {MODEL_ID}...")
    
    for index, row in df.iterrows():
        nombre_original = str(row['Nombre del Juego (Texto OCR)'])
        
        if not nombre_original or nombre_original.lower() == 'nan':
            continue
            
        prompt = f"""
        Eres un experto en bases de datos de videojuegos. Identifica el videojuego basándote en este texto extraído por OCR: "{nombre_original}".
        Ignora palabras innecesarias como PS4, PS5, Switch, Collector's Edition, etc.
        
        Devuelve las siguientes dos claves:
        1. "resumen": Un breve resumen del argumento en español (máximo 2 oraciones). Si no es válido, devuelve "No encontrado".
        2. "calificacion": La calificación general estimada en plataformas como IMDb o Metacritic (ej. "8.5/10"). Si no es un juego válido, devuelve "N/D".
        """
        
        try:
            # 4. Nueva sintaxis de llamada a la API
            response = client.models.generate_content(
                model=MODEL_ID,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.1,
                    response_mime_type="application/json", # Fuerza respuesta en formato JSON limpio
                )
            )
            
            # Parsear el JSON devuelto por la API
            datos = json.loads(response.text)
            
            # Asignar valores
            df.at[index, "Resumen del Argumento"] = datos.get("resumen", "Error de lectura")
            df.at[index, "Calificación en IMDB"] = datos.get("calificacion", "Error de lectura")
            
        except Exception as e:
            df.at[index, "Resumen del Argumento"] = "Error de API"
            df.at[index, "Calificación en IMDB"] = "Error"
            print(f"Error procesando '{nombre_original}': {str(e)}")
        
        # Pausa para respetar límites de cuota (Rate Limits)
        time.sleep(4)
        
        # Autoguardado y progreso cada 5 juegos
        if (index + 1) % 5 == 0:
            print(f"Progreso: [{index + 1}/{len(df)}] Último procesado: {nombre_original}")
            df.to_csv(archivo_salida, index=False, encoding='utf-8-sig')

    # Guardado final
    df.to_csv(archivo_salida, index=False, encoding='utf-8-sig')
    print(f"\nProceso finalizado exitosamente. Archivo guardado como: {archivo_salida}")

if __name__ == "__main__":
    archivo_origen = "Lista_Juegos_Extraidos.xlsx"
    archivo_destino = "Lista_Juegos_Completada.csv"
    
    procesar_juegos(archivo_origen, archivo_destino)