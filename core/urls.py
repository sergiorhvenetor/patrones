from django.urls import path
from . import views

# El 'app_name' te permite espaciar las rutas (namespacing). 
# Así en tus plantillas podrás usar {% url 'patterns:catalog' %}, {% url 'patterns:detail' pattern.slug %}, etc.
app_name = 'patterns'

urlpatterns = [
    # -------------------------------------------------------------------------
    # CATÁLOGO PRINCIPAL Y FILTRADO
    # -------------------------------------------------------------------------
    # Ruta: / (Muestra todos los patrones y soporta filtros ej: /?category=vestidos)
    path(
        '', 
        views.PatternListView.as_view(), 
        name='catalog'
    ),

    # -------------------------------------------------------------------------
    # ÁREA DEL CLIENTE / MI ARMARIO DE PATRONES
    # -------------------------------------------------------------------------
    # Ruta: /mi-biblioteca/ (Muestra los patrones comprados por el usuario)
    path(
        'mi-biblioteca/', 
        views.UserLibraryView.as_view(), 
        name='user_library'
    ),

    # -------------------------------------------------------------------------
    # DETALLE DE PRODUCTO Y RESEÑAS
    # --------------------------------.-----------------------------------------
    # Ruta: /patrones/vestido-verano-envolvente/ (Muestra tallas, PDF info, fotos)
    path(
        'patrones/<slug:slug>/', 
        views.PatternDetailView.as_view(), 
        name='detail'
    ),
    
    # Ruta de acción (POST) para guardar una nueva reseña o foto de costura
    path(
        'patrones/<slug:pattern_slug>/reseña/', 
        views.add_review, 
        name='add_review'
    ),

    # -------------------------------------------------------------------------
    # DESCARGA CRÍTICA Y SEGURA DE ARCHIVOS (PDFs / ZIPs)
    # -------------------------------------------------------------------------
    # Ruta: /descargar/550e8400-e29b-41d4-a716-446655440000/
    # Utilizamos un conversor de tipo <uuid:> para asegurarnos de que la URL 
    # solo acepte IDs criptográficamente seguros generados por el DigitalDownload.
    path(
        'descargar/<uuid:download_id>/', 
        views.secure_pattern_download, 
        name='secure_download'
    ),
]