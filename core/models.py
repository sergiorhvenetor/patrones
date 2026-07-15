from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Nombre")
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True, verbose_name="Descripción")
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children')

    class Meta:
        verbose_name = "Categoría"
        verbose_name_plural = "Categorías"

    def __str__(self):
        return self.name


class Pattern(models.Model):
    class Difficulty(models.TextChoices):
        PRINCIPIANTE = 'PRINCIPIANTE', 'Principiante'
        INTERMEDIO = 'INTERMEDIO', 'Intermedio'
        AVANZADO = 'AVANZADO', 'Avanzado'
        EXPERTO = 'EXPERTO', 'Experto'

    class GarmentType(models.TextChoices):
        MUJER = 'MUJER', 'Mujer'
        HOMBRE = 'HOMBRE', 'Hombre'
        INFANTIL = 'INFANTIL', 'Infantil'
        UNISEX = 'UNISEX', 'Unisex'

    title = models.CharField(max_length=200, verbose_name="Título del Patrón")
    slug = models.SlugField(max_length=200, unique=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='patterns')
    description = models.TextField(verbose_name="Descripción detallada")
    
    # Especificaciones de Costura
    difficulty = models.CharField(max_length=20, choices=Difficulty.choices, default=Difficulty.PRINCIPIANTE)
    garment_type = models.CharField(max_length=20, choices=GarmentType.choices, default=GarmentType.MUJER)
    recommended_fabrics = models.TextField(verbose_name="Telas recomendadas", help_text="Ej: Algodón, Lino, punto jersey...")
    notions = models.TextField(verbose_name="Materiales necesarios / Nociones", help_text="Ej: 5 botones de 15mm, cremallera invisible de 40cm...")
    sewing_time_hours = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True, verbose_name="Tiempo estimado (horas)")
    
    # Multimedia promocional
    cover_image = models.ImageField(upload_to='patterns/covers/')
    technical_drawing = models.ImageField(upload_to='patterns/tech_drawings/', null=True, blank=True, verbose_name="Dibujo técnico / Esquema")
    size_chart_image = models.ImageField(upload_to='patterns/size_charts/', null=True, blank=True, verbose_name="Tabla de tallas y medidas")
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class PatternVariant(models.Model):
    """
    Representa las diferentes opciones de compra de un mismo patrón.
    Ejemplo: 'Tallas 34-46 (Estándar)' o 'Tallas 48-58 (Curvy)'.
    """
    pattern = models.ForeignKey(Pattern, on_delete=models.CASCADE, related_name='variants')
    sku = models.CharField(max_length=50, unique=True, verbose_name="SKU")
    name = models.CharField(max_length=100, verbose_name="Nombre de la variante / Rango de tallas")
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.00)])
    is_default = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.pattern.title} - {self.name} (${self.price})"


class PatternFile(models.Model):
    """
    Archivos descargables adjuntos a una variante (PDFs A4, A0, Instrucciones).
    Se almacenan protegidos para no servir URLs públicas directas.
    """
    class FileFormat(models.TextChoices):
        A4_LETTER = 'A4_LETTER', 'Impresión casera (A4 / Carta)'
        A0_COPYSHOP = 'A0_COPYSHOP', 'Copistería / Gran formato (A0)'
        PROJECTOR = 'PROJECTOR', 'Archivo para Proyector (Capas optimizadas)'
        INSTRUCTIONS = 'INSTRUCTIONS', 'Manual de Instrucciones (PDF)'
        ZIP_BUNDLE = 'ZIP_BUNDLE', 'Paquete completo (ZIP)'

    variant = models.ForeignKey(PatternVariant, on_delete=models.CASCADE, related_name='files')
    file_type = models.CharField(max_length=20, choices=FileFormat.choices)
    file = models.FileField(upload_to='secure_patterns/files/')
    file_name = models.CharField(max_length=150, help_text="Nombre amigable que verá el usuario al descargar")
    version = models.CharField(max_length=20, default="1.0", help_text="Para notificar actualizaciones de patrones")

    def __str__(self):
        return f"{self.variant.pattern.title} [{self.get_file_type_display()}]"


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pendiente de pago'
        PAID = 'PAID', 'Pagado'
        CANCELLED = 'CANCELLED', 'Cancelado'
        REFUNDED = 'REFUNDED', 'Reembolsado'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='orders')
    email = models.EmailField(verbose_name="Correo electrónico para envío de archivos")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Pedido {self.id} - {self.status}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    variant = models.ForeignKey(PatternVariant, on_delete=models.PROTECT)
    price_at_purchase = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.variant.name} en Pedido {self.order.id}"


class DigitalDownload(models.Model):
    """
    Controla los tokens de acceso y límites de descarga por cada archivo comprado
    para evitar que los usuarios compartan enlaces públicamente.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order_item = models.ForeignKey(OrderItem, on_delete=models.CASCADE, related_name='downloads')
    pattern_file = models.ForeignKey(PatternFile, on_delete=models.CASCADE)
    downloads_count = models.PositiveIntegerField(default=0)
    max_downloads = models.PositiveIntegerField(default=10, help_text="Límite máximo de descargas permitidas")
    expires_at = models.DateTimeField(null=True, blank=True, help_text="Dejar en blanco si no caduca")
    last_downloaded_at = models.DateTimeField(null=True, blank=True)

    def can_download(self):
        if self.downloads_count >= self.max_downloads:
            return False
        # Aquí se puede añadir lógica adicional de expiración por fecha
        return True

    def __str__(self):
        return f"Acceso a {self.pattern_file.file_name} (Descargas: {self.downloads_count}/{self.max_downloads})"


class Review(models.Model):
    pattern = models.ForeignKey(Pattern, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField()
    size_made = models.CharField(max_length=50, blank=True, verbose_name="Talla confeccionada", help_text="Ej: Talla 40 con ajustes en el pecho")
    made_garment_photo = models.ImageField(upload_to='reviews/customer_makes/', null=True, blank=True, verbose_name="Foto del proyecto terminado")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('pattern', 'user')

    def __str__(self):
        return f"Reseña de {self.user.username} para {self.pattern.title} ({self.rating}/5)"

# Create your models here.
