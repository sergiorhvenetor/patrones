from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from core.models import Category, Pattern, PatternVariant

class PatternStoreTests(TestCase):
    def setUp(self):
        # Create test category
        self.category = Category.objects.create(
            name="Vestidos Test",
            slug="vestidos-test",
            description="Categoría de prueba"
        )
        # Create test pattern
        self.pattern = Pattern.objects.create(
            title="Patrón Test de Vestido",
            slug="patron-test-vestido",
            category=self.category,
            description="Un patrón de prueba para los tests",
            difficulty=Pattern.Difficulty.PRINCIPIANTE,
            garment_type=Pattern.GarmentType.MUJER,
            recommended_fabrics="Algodón",
            notions="Hilos"
        )
        # Create test variant
        self.variant = PatternVariant.objects.create(
            pattern=self.pattern,
            sku="TEST-SKU-1",
            name="Tallas 36-40",
            price=9.99,
            is_default=True
        )

    def test_catalog_view(self):
        """El catálogo debe cargarse correctamente y mostrar los patrones."""
        response = self.client.get(reverse('patterns:catalog'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Patrón Test de Vestido")
        self.assertContains(response, "Vestidos Test")

    def test_detail_view(self):
        """La vista de detalle del patrón debe cargarse con sus detalles."""
        response = self.client.get(reverse('patterns:detail', kwargs={'slug': self.pattern.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Patrón Test de Vestido")
        self.assertContains(response, "Tallas 36-40")
        self.assertContains(response, "9.99")

    def test_signup_flow(self):
        """El formulario de registro debe crear un nuevo usuario con éxito."""
        response = self.client.post(reverse('signup'), {
            'username': 'juanito',
            'email': 'juanito@example.com',
            'password1': 'JuanitoPass123',
            'password2': 'JuanitoPass123'
        })
        self.assertEqual(response.status_code, 302) # Redirect to catalog
        self.assertTrue(User.objects.filter(username='juanito').exists())

    def test_library_view_requires_login(self):
        """La biblioteca debe redirigir a inicio de sesión si el usuario no está autenticado."""
        response = self.client.get(reverse('patterns:user_library'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)
