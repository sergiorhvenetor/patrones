from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from core.models import Category, Pattern, PatternVariant, PatternFile, Order, OrderItem, DigitalDownload, Review
import decimal
import uuid

class Command(BaseCommand):
    help = "Poblar la base de datos con datos de prueba realistas para la tienda de patrones."

    def handle(self, *args, **options):
        self.stdout.write("Iniciando la siembra de la base de datos...")

        # 1. Limpiar datos existentes
        self.stdout.write("Limpiando datos antiguos...")
        Review.objects.all().delete()
        DigitalDownload.objects.all().delete()
        OrderItem.objects.all().delete()
        Order.objects.all().delete()
        PatternFile.objects.all().delete()
        PatternVariant.objects.all().delete()
        Pattern.objects.all().delete()
        Category.objects.all().delete()
        User.objects.filter(is_superuser=False).delete()

        # 2. Crear Usuarios de prueba
        self.stdout.write("Creando usuarios...")
        # Superusuario
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
            self.stdout.write("  -> Superusuario 'admin' creado (clave: admin123)")

        maria = User.objects.create_user('maria', 'maria@example.com', 'maria123')
        sofia = User.objects.create_user('sofia', 'sofia@example.com', 'sofia123')
        self.stdout.write("  -> Clientes 'maria' y 'sofia' creados (clave: maria123 / sofia123)")

        # 3. Crear Categorías
        self.stdout.write("Creando categorías...")
        vestidos = Category.objects.create(
            name="Vestidos",
            slug="vestidos",
            description="Patrones de vestidos para todas las estaciones, desde playeros hasta de fiesta."
        )
        blusas = Category.objects.create(
            name="Blusas & Tops",
            slug="blusas-tops",
            description="Tops sencillos, blusas estructuradas y camisas elegantes."
        )
        pantalones = Category.objects.create(
            name="Pantalones & Faldas",
            slug="pantalones-faldas",
            description="Pantalones de vestir, jeans de corte recto, shorts y faldas elegantes."
        )
        abrigos = Category.objects.create(
            name="Abrigos & Chaquetas",
            slug="abrigos",
            description="Chaquetas vaqueras, blazers, gabardinas y abrigos de invierno."
        )
        self.stdout.write(f"  -> {Category.objects.count()} categorías creadas.")

        # In-memory transparent 1x1 GIF for dummy images
        tiny_gif = (
            b'\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00'
            b'\xff\xff\xff\x21\xf9\x04\x01\x00\x00\x00\x00\x2c\x00\x00\x00\x00'
            b'\x01\x00\x01\x00\x00\x02\x02\x4c\x01\x00\x3b'
        )

        def get_dummy_image(name):
            return SimpleUploadedFile(name, tiny_gif, content_type="image/gif")

        # 4. Crear Patrones y Variantes
        self.stdout.write("Creando patrones...")

        # Patrón 1: Vestido Envolvente (Principiante)
        patron_vestido = Pattern.objects.create(
            title="Vestido de Verano Envolvente 'Aura'",
            slug="vestido-verano-envolvente",
            category=vestidos,
            description="Un precioso vestido cruzado de silueta fluida, con escote en V y manga corta con volantes opcionales. Es sumamente favorecedor y muy fácil de coser.",
            difficulty=Pattern.Difficulty.PRINCIPIANTE,
            garment_type=Pattern.GarmentType.MUJER,
            recommended_fabrics="Viscosa, lino lavado, crespón de seda, algodón ligero o popelín.",
            notions="Hilos combinados, 1.5 metros de bies, 50cm de entretela ligera para el escote.",
            sewing_time_hours=3.5,
            cover_image=get_dummy_image("vestido_aura.gif"),
            technical_drawing=get_dummy_image("vestido_aura_tech.gif"),
            size_chart_image=get_dummy_image("vestido_aura_sizes.gif"),
        )

        v1_vestido = PatternVariant.objects.create(
            pattern=patron_vestido,
            sku="HP-VEST-AURA-STD",
            name="Tallas 34-46 (Estándar)",
            price=decimal.Decimal("9.90"),
            is_default=True
        )
        v2_vestido = PatternVariant.objects.create(
            pattern=patron_vestido,
            sku="HP-VEST-AURA-CURV",
            name="Tallas 48-58 (Plus / Curvy)",
            price=decimal.Decimal("11.90"),
            is_default=False
        )

        # Patrón 2: Top Camisero con Volantes (Intermedio)
        patron_top = Pattern.objects.create(
            title="Top Camisero 'Lina' con Volantes",
            slug="top-camisero-volantes",
            category=blusas,
            description="Top de verano con cuello camisero, botonadura frontal y detalles de volantes en las sisas. Ideal para dar un toque romántico a tu armario diario.",
            difficulty=Pattern.Difficulty.INTERMEDIO,
            garment_type=Pattern.GarmentType.MUJER,
            recommended_fabrics="Batista de algodón, plumeti, cambray ligero, lino fino.",
            notions="6 botones de nácar de 10mm, entretela de cuello de camisa.",
            sewing_time_hours=5.0,
            cover_image=get_dummy_image("top_lina.gif"),
            technical_drawing=get_dummy_image("top_lina_tech.gif"),
            size_chart_image=get_dummy_image("top_lina_sizes.gif"),
        )

        v1_top = PatternVariant.objects.create(
            pattern=patron_top,
            sku="HP-TOP-LINA-STD",
            name="Tallas 34-46 (Estándar)",
            price=decimal.Decimal("8.50"),
            is_default=True
        )

        # Patrón 3: Pantalón de Lino (Avanzado)
        patron_pantalon = Pattern.objects.create(
            title="Pantalón de Lino 'Sienna' de Talle Alto",
            slug="pantalon-lino-talle-alto",
            category=pantalones,
            description="Pantalón sastre holgado, de tiro alto con pinzas delanteras, bolsillos laterales inclinados y pernera ancha. Perfecto para looks frescos pero profesionales.",
            difficulty=Pattern.Difficulty.AVANZADO,
            garment_type=Pattern.GarmentType.MUJER,
            recommended_fabrics="Lino de peso medio, sarga de algodón, Tencel pesado o gabardina de lino.",
            notions="Cremallera de pantalón de 18cm, 1 botón de coco de 25mm, entretela para cinturilla.",
            sewing_time_hours=8.0,
            cover_image=get_dummy_image("pantalon_sienna.gif"),
            technical_drawing=get_dummy_image("pantalon_sienna_tech.gif"),
            size_chart_image=get_dummy_image("pantalon_sienna_sizes.gif"),
        )

        v1_pantalon = PatternVariant.objects.create(
            pattern=patron_pantalon,
            sku="HP-PANT-SIENNA-ALL",
            name="Tallas de 34 a 56 (Todo en uno)",
            price=decimal.Decimal("14.90"),
            is_default=True
        )

        # Patrón 4: Abrigo de Paño Sastre (Experto)
        patron_abrigo = Pattern.objects.create(
            title="Abrigo de Invierno Sastre 'Nórdico'",
            slug="abrigo-pano-sastre",
            category=abrigos,
            description="Una obra maestra de sastrería. Abrigo largo estructurado, cruzado con doble abotonadura, cuello solapa clásica y bolsillos de vivo con tapeta. Totalmente forrado.",
            difficulty=Pattern.Difficulty.EXPERTO,
            garment_type=Pattern.GarmentType.UNISEX,
            recommended_fabrics="Paño de lana gruesa, cashmere, franela pesada de abrigo. Forro de acetato o satén de viscosa.",
            notions="6 botones de abrigo de 30mm, 2 botones interiores planos de soporte, hombreras de sastre, crin de caballo o entretela tejida pesada para solapas.",
            sewing_time_hours=24.0,
            cover_image=get_dummy_image("abrigo_nordico.gif"),
            technical_drawing=get_dummy_image("abrigo_nordico_tech.gif"),
            size_chart_image=get_dummy_image("abrigo_nordico_sizes.gif"),
        )

        v1_abrigo = PatternVariant.objects.create(
            pattern=patron_abrigo,
            sku="HP-ABR-NORD-ALL",
            name="Rango completo Tallas 34-58",
            price=decimal.Decimal("19.90"),
            is_default=True
        )

        self.stdout.write(f"  -> {Pattern.objects.count()} patrones creados con sus variantes.")

        # 5. Crear Archivos Descargables de Patrón (PatternFile)
        self.stdout.write("Adjuntando archivos a variantes...")

        # Para Vestido (Estándar)
        file1_vestido = PatternFile.objects.create(
            variant=v1_vestido,
            file_type=PatternFile.FileFormat.A4_LETTER,
            file=SimpleUploadedFile("HP-VEST-AURA-A4.pdf", b"Contenido del PDF casero A4 de vestido Aura", content_type="application/pdf"),
            file_name="Vestido Aura - Impresión Casera (A4 / Carta)",
            version="1.2"
        )
        file2_vestido = PatternFile.objects.create(
            variant=v1_vestido,
            file_type=PatternFile.FileFormat.INSTRUCTIONS,
            file=SimpleUploadedFile("HP-VEST-AURA-INSTRUCTIONS.pdf", b"Guia de confeccion detallada en PDF", content_type="application/pdf"),
            file_name="Vestido Aura - Cuaderno de Instrucciones Ilustrado",
            version="1.2"
        )

        # Para Top
        file1_top = PatternFile.objects.create(
            variant=v1_top,
            file_type=PatternFile.FileFormat.A4_LETTER,
            file=SimpleUploadedFile("HP-TOP-LINA-A4.pdf", b"Contenido del PDF casero A4 de top Lina", content_type="application/pdf"),
            file_name="Top Lina - Impresión Casera (A4 / Carta)",
            version="1.0"
        )

        # Para Pantalón
        file1_pantalon = PatternFile.objects.create(
            variant=v1_pantalon,
            file_type=PatternFile.FileFormat.ZIP_BUNDLE,
            file=SimpleUploadedFile("HP-SIENNA-BUNDLE.zip", b"ZIP con A4, A0 e instrucciones", content_type="application/zip"),
            file_name="Pantalón Sienna - Paquete Completo (A4, A0 e Instrucciones)",
            version="1.1"
        )

        self.stdout.write(f"  -> {PatternFile.objects.count()} archivos físicos adjuntados de forma segura.")

        # 6. Crear Pedidos Completados e Items para los Clientes (maria, sofia)
        self.stdout.write("Generando pedidos simulados...")

        # Pedido de Maria (Ha comprado Vestido Estándar y Top Estándar)
        pedido_maria = Order.objects.create(
            id=uuid.UUID("a123bc45-de67-8901-2345-6789abcdef01"),
            user=maria,
            email=maria.email,
            status=Order.Status.PAID,
            total_amount=v1_vestido.price + v1_top.price
        )

        item_m1 = OrderItem.objects.create(
            order=pedido_maria,
            variant=v1_vestido,
            price_at_purchase=v1_vestido.price
        )
        item_m2 = OrderItem.objects.create(
            order=pedido_maria,
            variant=v1_top,
            price_at_purchase=v1_top.price
        )

        # Pedido de Sofia (Ha comprado el Pantalón)
        pedido_sofia = Order.objects.create(
            id=uuid.UUID("b9876543-21fe-dcba-0987-654321fedcba"),
            user=sofia,
            email=sofia.email,
            status=Order.Status.PAID,
            total_amount=v1_pantalon.price
        )
        item_s1 = OrderItem.objects.create(
            order=pedido_sofia,
            variant=v1_pantalon,
            price_at_purchase=v1_pantalon.price
        )

        # 7. Crear los DigitalDownload tokens para que aparezcan en su armario
        self.stdout.write("Generando enlaces de descarga seguros (DigitalDownload)...")

        # Maria tiene 2 archivos para el vestido y 1 para el top
        DigitalDownload.objects.create(
            order_item=item_m1,
            pattern_file=file1_vestido,
            downloads_count=2,
            max_downloads=10
        )
        DigitalDownload.objects.create(
            order_item=item_m1,
            pattern_file=file2_vestido,
            downloads_count=0,
            max_downloads=10
        )
        DigitalDownload.objects.create(
            order_item=item_m2,
            pattern_file=file1_top,
            downloads_count=1,
            max_downloads=10
        )

        # Sofia tiene el ZIP del pantalón
        DigitalDownload.objects.create(
            order_item=item_s1,
            pattern_file=file1_pantalon,
            downloads_count=0,
            max_downloads=15
        )

        self.stdout.write(f"  -> {DigitalDownload.objects.count()} accesos de descarga digital configurados.")

        # 8. Crear Reseñas de prueba
        self.stdout.write("Escribiendo reseñas de prueba...")

        Review.objects.create(
            pattern=patron_vestido,
            user=maria,
            rating=5,
            comment="¡Un patrón bellísimo! Es la primera vez que coso un vestido cruzado y las instrucciones con gráficos me guiaron perfectamente en la confección de los volantes. Totalmente recomendado para principiantes.",
            size_made="Talla 40 (sin adaptaciones)",
            made_garment_photo=get_dummy_image("maria_make_vestido.gif")
        )

        Review.objects.create(
            pattern=patron_vestido,
            user=sofia,
            rating=4,
            comment="El corte es súper favorecedor. Las medidas de la tabla se corresponden perfectamente. Lo hice en lino lavado y la caída es espectacular. Tuve que acortar un poco el largo porque soy bajita.",
            size_made="Talla 44 (con 3cm menos en el bajo)"
        )

        self.stdout.write(f"  -> {Review.objects.count()} reseñas iniciales creadas.")

        self.stdout.write(self.style.SUCCESS("¡Siembra de base de datos exitosa! Todo listo para probar."))
