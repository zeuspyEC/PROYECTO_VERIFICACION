# Guia de Despliegue - Immigration CRM

## Opciones de Despliegue

Django es una aplicacion de servidor que requiere un backend. Las opciones son:

### Opcion 1: Google Cloud Run (Recomendado)

Cloud Run permite ejecutar contenedores Docker serverless.

#### Pasos:

1. **Instalar Google Cloud CLI**
```bash
# Windows (PowerShell como Admin)
(New-Object Net.WebClient).DownloadFile("https://dl.google.com/dl/cloudsdk/channels/rapid/GoogleCloudSDKInstaller.exe", "$env:Temp\GoogleCloudSDKInstaller.exe")
& $env:Temp\GoogleCloudSDKInstaller.exe

# Linux
curl https://sdk.cloud.google.com | bash
exec -l $SHELL
```

2. **Autenticarse en Google Cloud**
```bash
gcloud auth login
gcloud config set project proyecto-verificacion-bb7b0
```

3. **Habilitar APIs necesarias**
```bash
gcloud services enable run.googleapis.com
gcloud services enable cloudbuild.googleapis.com
```

4. **Construir y desplegar**
```bash
# Desde la carpeta del proyecto
gcloud run deploy immigration-crm \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars DJANGO_DEBUG=False,DJANGO_SECRET_KEY=tu-clave-secreta-aqui
```

5. **Obtener URL**
Despues del despliegue, obtendras una URL como:
`https://immigration-crm-xxxx-uc.a.run.app`

---

### Opcion 2: Railway.app (Mas Simple)

Railway ofrece despliegue facil desde GitHub.

#### Pasos:

1. Sube el proyecto a GitHub
2. Ve a [railway.app](https://railway.app)
3. Conecta tu repositorio
4. Railway detectara Django automaticamente
5. Configura las variables de entorno:
   - `DJANGO_SECRET_KEY`: Una clave segura
   - `DJANGO_DEBUG`: False
   - `DJANGO_ALLOWED_HOSTS`: .railway.app

---

### Opcion 3: Render.com

#### Pasos:

1. Crea cuenta en [render.com](https://render.com)
2. Nuevo > Web Service
3. Conecta tu repositorio
4. Configura:
   - Build Command: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`
   - Start Command: `gunicorn config.wsgi:application`
5. Variables de entorno igual que arriba

---

### Opcion 4: PythonAnywhere (Gratis para pruebas)

1. Crea cuenta en [pythonanywhere.com](https://pythonanywhere.com)
2. Sube tu codigo via GitHub o ZIP
3. Configura WSGI apuntando a tu proyecto
4. Funciona con tier gratuito

---

## Configuracion de Firebase

### Service Account Key

Para usar Firestore real (no MockFirestore):

1. Ve a [Firebase Console](https://console.firebase.google.com)
2. Proyecto > Configuracion > Cuentas de servicio
3. Genera nueva clave privada
4. Guarda como `serviceAccountKey.json` en la raiz del proyecto
5. **NUNCA** subas este archivo a GitHub

### Variables de Entorno Requeridas

```
DJANGO_SECRET_KEY=genera-una-clave-segura-de-50-caracteres
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=tu-dominio.com,.run.app
FIREBASE_API_KEY=AIzaSyCCy1BBtH4g-4_hZ-ISGSlGtxqbBx_cknA
FIREBASE_PROJECT_ID=proyecto-verificacion-bb7b0
```

---

## Despliegue Local (Desarrollo)

```bash
# 1. Activar entorno virtual
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Aplicar migraciones
python manage.py migrate

# 4. Recolectar archivos estaticos
python manage.py collectstatic --noinput

# 5. Ejecutar servidor
python manage.py runserver

# 6. Abrir en navegador
# http://localhost:8000
```

---

## Verificacion Post-Despliegue

1. **Login**: Verifica que el login funcione
2. **Dashboard**: Confirma que carga las estadisticas
3. **Clientes**: Crea un cliente de prueba
4. **Documentos**: Sube un PDF y verifica extraccion
5. **Citas**: Agenda una cita de prueba

---

## Solucion de Problemas

### Error: "Servicio de extraccion no disponible"
- Instalar PyMuPDF: `pip install PyMuPDF`

### Error: "Firebase initialization error"
- Verificar que `serviceAccountKey.json` existe
- O el sistema usara MockFirestore (datos en memoria)

### Error: "CSRF verification failed"
- Verificar ALLOWED_HOSTS incluye tu dominio
- Verificar que usas HTTPS en produccion

### Estaticos no cargan
- Ejecutar: `python manage.py collectstatic --noinput`
- Verificar STATIC_ROOT en settings.py
