import streamlit as st
import pandas as pd
from pypmml import Model
import os

# --- 1. CONFIGURACIÓN VISUAL ---
st.set_page_config(
    page_title="Asistente Médico IA",
    page_icon="⚕️",
    layout="wide"
)

# Estilos CSS: MODO OSCURO (High Contrast)
st.markdown("""
    <style>
    /* Fondo General Oscuro */
    .stApp {
        background-color: #0E1117;
        color: #FAFAFA;
    }
    
    /* Inputs (Cajas de texto/número) */
    div[data-baseweb="input"] {
        background-color: #262730;
        color: white;
    }
    div[data-baseweb="select"] {
        background-color: #262730;
        color: white;
    }
    
    /* Botones */
    .stButton>button {
        background-color: #0d6efd; 
        color: white; 
        border: none; 
        border-radius: 8px; 
        height: 3em; 
        font-weight: bold;
        transition: all 0.3s;
    }
    .stButton>button:hover { 
        background-color: #0043a8; 
        box-shadow: 0 4px 12px rgba(13, 110, 253, 0.4); 
    }

    /* TARJETAS DE RESULTADO (MODO OSCURO) */
    .resultado-card {
        background-color: #262730; /* Gris oscuro */
        padding: 20px; 
        border-radius: 12px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.5); 
        text-align: center; 
        margin-bottom: 10px;
        border-left: 5px solid #0d6efd;
    }
    
    /* Título del modelo en la tarjeta */
    .card-title {
        color: #A0A0A0;
        font-weight: 600;
        font-size: 0.9em;
        text-transform: uppercase;
        letter-spacing: 1px;
    }

    /* Resultado principal (Medicina) */
    .medicina-tag {
        font-size: 1.4em; 
        font-weight: 800; 
        color: #61dafb; /* Cyan brillante para resaltar en oscuro */
        margin: 15px 0;
        text-shadow: 0 0 10px rgba(97, 218, 251, 0.3);
    }
    
    /* Texto de confianza */
    .confianza-text {
        color: #E0E0E0; 
        font-size: 0.9em;
    }
    </style>
    """, unsafe_allow_html=True)

st.title("⚕️ Asistente de Decisión Médica")
st.markdown("### IA para recomendación de tratamiento farmacológico")

# --- 2. CARGAR MODELOS ---
@st.cache_resource
def load_models():
    try:
        # AJUSTA LOS NOMBRES DE TUS ARCHIVOS PMML AQUÍ SI SON DIFERENTES
        tree = Model.load('arbolMedicina.pmml')
        bayes = Model.load('bayesMedicina.pmml')
        logistic = Model.load('logisticaMedicina.pmml')
        return tree, bayes, logistic
    except Exception as e:
        st.error(f"Error cargando modelos: {e}")
        return None, None, None

model_tree, model_bayes, model_logistic = load_models()

# --- 3. PARÁMETROS REALES (Calculados de tu CSV original) ---
SCALING_PARAMS = {
    'Temperature': {'mean': 38.0989, 'std': 1.1389},
    'Age':         {'mean': 51.1520, 'std': 28.8734},
    'BMI':         {'mean': 26.4432, 'std': 4.9012},
    'Humidity':    {'mean': 60.5944, 'std': 17.0585},
    'AQI':         {'mean': 248.4930,'std': 143.7052},
    'Heart_Rate':  {'mean': 80.1440, 'std': 11.7920}
}

# --- 4. FORMULARIO DE ENTRADA ---
st.write("---")
st.subheader("📝 Ficha del Paciente")

with st.container():
    # Bloque 1: Signos Vitales
    st.markdown("#### 🩺 Signos Vitales")
    c1, c2, c3, c4 = st.columns(4)
    with c1: temp = st.number_input("Temperatura (°C)", value=37.5, step=0.1, format="%.1f")
    with c2: heart = st.number_input("Frecuencia Cardíaca", value=80)
    with c3: bmi = st.number_input("IMC (BMI)", value=24.0, step=0.1)
    with c4: bp = st.selectbox("Presión Arterial", ["Normal", "High", "Low"])

    # Bloque 2: Datos Demográficos y Ambiente
    st.markdown("#### 👤 Datos Generales")
    c5, c6, c7, c8 = st.columns(4)
    with c5: age = st.number_input("Edad", min_value=1, max_value=120, value=45)
    with c6: gender = st.selectbox("Género", ["Male", "Female"])
    with c7: aqi = st.number_input("Calidad Aire (AQI)", value=100)
    with c8: humidity = st.number_input("Humedad (%)", value=50)

    # Bloque 3: Síntomas y Estado
    st.markdown("#### 🤒 Síntomas")
    c9, c10, c11, c12 = st.columns(4)
    with c10: headache = st.checkbox("Dolor de Cabeza")
    with c11: body_ache = st.checkbox("Dolor Corporal")
    with c12: fatigue = st.checkbox("Fatiga")

    # Bloque 4: Historial (SIN MEDICACIÓN PREVIA)
    st.markdown("#### 📋 Historial Médico")
    # Reducimos a 2 columnas ya que quitamos medicación previa
    col_hist1, col_hist2 = st.columns(2)
    with col_hist1:
        chronic = st.checkbox("Condiciones Crónicas")
        allergies = st.checkbox("Alergias")
    with col_hist2:
        smoke = st.checkbox("Fumador")
        alcohol = st.checkbox("Consume Alcohol")
    
    # Bloque 5: Estilo de Vida
    st.markdown("#### 🏃 Estilo de Vida")
    col_vida1, col_vida2 = st.columns(2)
    with col_vida1: activity = st.selectbox("Actividad Física", ["Active", "Moderate", "Sedentary"])
    with col_vida2: diet = st.selectbox("Dieta", ["Non-Vegetarian", "Vegetarian", "Vegan"])

# --- 5. PREPROCESAMIENTO ---
# Lista EXACTA de columnas FILTRADA (Sin las que mencionaste)
all_columns = [
    'Temperature', 'Age', 'BMI', 'Humidity', 'AQI', 'Heart_Rate', 
    'Gender_Male', 
    'Headache_Yes', 'Body_Ache_Yes', 'Fatigue_Yes', 
    'Chronic_Conditions_Yes', 'Allergies_Yes', 'Smoking_History_Yes', 'Alcohol_Consumption_Yes', 
    'Physical_Activity_Moderate', 'Physical_Activity_Sedentary', 
    'Diet_Type_Vegan', 'Diet_Type_Vegetarian', 
    'Blood_Pressure_Low', 'Blood_Pressure_Normal', 
]

input_dict = {col: 0 for col in all_columns}

# Función Estandarización
def standardize(value, col_name):
    params = SCALING_PARAMS.get(col_name)
    if not params: return value
    return (value - params['mean']) / params['std']

# 1. Asignar Numéricos
input_dict['Temperature'] = standardize(temp, 'Temperature')
input_dict['Age'] = standardize(age, 'Age')
input_dict['BMI'] = standardize(bmi, 'BMI')
input_dict['Humidity'] = standardize(humidity, 'Humidity')
input_dict['AQI'] = standardize(aqi, 'AQI')
input_dict['Heart_Rate'] = standardize(heart, 'Heart_Rate')

# 2. One-Hot Encoding
if gender == "Male": input_dict['Gender_Male'] = 1
if headache: input_dict['Headache_Yes'] = 1
if body_ache: input_dict['Body_Ache_Yes'] = 1
if fatigue: input_dict['Fatigue_Yes'] = 1
if chronic: input_dict['Chronic_Conditions_Yes'] = 1
if allergies: input_dict['Allergies_Yes'] = 1
if smoke: input_dict['Smoking_History_Yes'] = 1
if alcohol: input_dict['Alcohol_Consumption_Yes'] = 1
if activity == "Moderate": input_dict['Physical_Activity_Moderate'] = 1
elif activity == "Sedentary": input_dict['Physical_Activity_Sedentary'] = 1
if diet == "Vegan": input_dict['Diet_Type_Vegan'] = 1
elif diet == "Vegetarian": input_dict['Diet_Type_Vegetarian'] = 1
if bp == "Low": input_dict['Blood_Pressure_Low'] = 1
elif bp == "Normal": input_dict['Blood_Pressure_Normal'] = 1

df_input = pd.DataFrame([input_dict])

# --- 6. RESULTADOS ---
st.divider()

if st.button("🚀 Generar Diagnóstico", type="primary"):
    st.write("### Recomendaciones Terapéuticas")
    
    col_mod1, col_mod2, col_mod3 = st.columns(3)

    def mostrar_tarjeta(modelo, nombre, col_ui):
        with col_ui:
            if modelo:
                try:
                    res = modelo.predict(df_input)
                    # Buscar columna predicción
                    cols = res.columns
                    pred_col = [c for c in cols if "predict" in c.lower() or "Recommended" in c][0]
                    
                    # Valor crudo (puede ser 0, 1, 2, 0.0, '0', etc.)
                    val_raw = res.iloc[0][pred_col]
                    val_str = str(val_raw).replace('.0', '') # Limpieza: "2.0" -> "2"

                    # Mapeo de Clases ROBUSTO
                    etiqueta = "Desconocido"
                    icono = "❓"
                    
                    if val_str == "0": 
                        etiqueta = "IBUPROFENO"
                        icono = "🔵"
                    elif val_str == "1": 
                        etiqueta = "METAMIZOL"
                        icono = "💉"
                    elif val_str == "2": 
                        etiqueta = "PARACETAMOL"
                        icono = "🟢"
                    else:
                        # Fallback por si sale algo raro
                        etiqueta = str(val_raw)

                    # --- BÚSQUEDA DE PROBABILIDAD ---
                    prob = 0.0
                    col_prob_exacta = f"probability({val_raw})"
                    
                    if col_prob_exacta in cols:
                        prob = res.iloc[0][col_prob_exacta]
                    else:
                        matches = [c for c in cols if "probability" in c.lower() and val_str in c]
                        if matches:
                            prob = res.iloc[0][matches[0]]
                        else:
                            cols_todas_probs = [c for c in cols if "probability" in c.lower()]
                            if cols_todas_probs:
                                prob = max([res.iloc[0][c] for c in cols_todas_probs])

                    # Renderizar Tarjeta Oscura
                    st.markdown(f"""
                    <div class="resultado-card">
                        <div class="card-title">{nombre}</div>
                        <div class="medicina-tag">{icono} {etiqueta}</div>
                        <div class="confianza-text">Confianza: <b>{prob*100:.1f}%</b></div>
                    </div>
                    """, unsafe_allow_html=True)
                    st.progress(float(prob))

                except Exception as e:
                    st.error(f"Error {nombre}: {e}")
            else:
                st.warning(f"{nombre} no disponible")

    mostrar_tarjeta(model_tree, "🌳 Árbol de Decisión", col_mod1)
    mostrar_tarjeta(model_bayes, "🤖 Naive Bayes", col_mod2)
    mostrar_tarjeta(model_logistic, "📈 Regresión Logística", col_mod3)