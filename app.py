import streamlit as st
import google.generativeai as genai
from PIL import Image
import httpx
import random
import datetime

# --- 1. CONFIGURACIÓN DE TUS LLAVES DESDE SECRETS ---
# Streamlit leerá automáticamente las llaves seguras que pusiste en 'Advanced settings'
GEMINI_KEY = st.secrets["GEMINI_API_KEY"]
SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]

# Inicializar Gemini
genai.configure(api_key=GEMINI_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')

st.set_page_config(page_title="Mi Armario IA", layout="wide")
st.title("👗 Mi Armario Inteligente")

headers = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}"
}

# --- 2. FUNCIÓN PARA GUARDAR EN SUPABASE ---
def guardar_en_supabase(imagen_bytes, nombre_archivo, categoria, color, corte, consejo):
    path = f"ropa/{nombre_archivo}"
    storage_url = f"{SUPABASE_URL}/storage/v1/object/fotos_ropa/{path}"
    
    with httpx.Client() as client:
        # Subir la foto al almacenamiento público
        client.post(storage_url, headers=headers, content=imagen_bytes)
        foto_url = f"{SUPABASE_URL}/storage/v1/object/public/fotos_ropa/{path}"
        
        # Guardar los datos del análisis en la base de datos
        nuevo_registro = {
            "foto_url": foto_url,
            "categoria": categoria,
            "color_principal": color,
            "tipo_corte": corte,
            "analisis_ia": consejo
        }
        db_url = f"{SUPABASE_URL}/rest/v1/mi_armario"
        client.post(db_url, headers=headers, json=nuevo_registro)
    st.success("¡Prenda guardada exitosamente en tu armario digital!")

# --- 3. INTERFAZ DE USUARIO: SUBIR ROPA ---
with st.container():
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📸 Añadir nueva prenda")
        archivo_subido = st.file_uploader("Sube una foto desde tu galería", type=["jpg", "png", "jpeg"])
        if archivo_subido:
            imagen = Image.open(archivo_subido)
            st.image(imagen, caption="Prenda seleccionada", width=250)

    with col2:
        if archivo_subido and st.button("🔮 Analizar con IA y Guardar"):
            with st.spinner("Tu estilista IA está examinando la prenda..."):
                # Pedimos a Gemini un análisis estructurado
                prompt = "Analiza esta prenda para un armario inteligente. Devuelve una respuesta con este formato exacto de 4 líneas:\nCategoria: (ej: Blusa)\nColor: (ej: Negro)\nCorte: (ej: Talle alto)\nConsejo: (Breve descripción de cómo ayuda a estilizar)"
                respuesta = model.generate_content([prompt, imagen])
                lineas = respuesta.text.split('\n')
                
                # Intentar extraer los datos limpiamente
                cat = lineas[0].replace("Categoria:", "").strip() if len(lineas) > 0 else "General"
                col = lineas[1].replace("Color:", "").strip() if len(lineas) > 1 else "Indefinido"
                cor = lineas[2].replace("Corte:", "").strip() if len(lineas) > 2 else "Estándar"
                con = respuesta.text
                
                # Convertir imagen a bytes para subirla
                archivo_subido.seek(0)
                bytes_imagen = archivo_subido.read()
                nombre_unico = f"{int(datetime.datetime.now().timestamp())}_{archivo_subido.name}"
                
                # Guardar datos reales
                guardar_en_supabase(bytes_imagen, nombre_unico, cat, col, cor, con)
                st.write(respuesta.text)

# --- 4. SECCIÓN DE GALERÍA Y CONSULTA ---
st.divider()
st.subheader("🗄️ Tu Colección Guardada")

try:
    with httpx.Client() as client:
        res = client.get(f"{SUPABASE_URL}/rest/v1/mi_armario?select=*", headers=headers)
        prendas = res.json()
        
    if prendas and isinstance(prendas, list):
        cols = st.columns(4)
        for idx, prenda in enumerate(prendas):
            with cols[idx % 4]:
                st.image(prenda["foto_url"], use_container_width=True)
                st.caption(f"**{prenda['categoria']}** - {prenda['color_principal']}")
    else:
        st.info("👗 ¡Tu armario digital está listo! Sube tu primera prenda arriba para comenzar a entrenar a tu IA.")

except Exception as e:
    st.info("👗 ¡Tu armario digital está listo! Sube tu primera prenda arriba para comenzar a entrenar a tu IA.")

