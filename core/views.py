from django import forms
from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.http import FileResponse, Http404, HttpResponseForbidden
from django.contrib import messages
from django.utils import timezone
from django.db.models import Avg, F, Prefetch
from .models import Pattern, Category, PatternVariant, DigitalDownload, Review, Order

class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Correo Electrónico")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email',)

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Este correo electrónico ya está registrado.")
        return email

def signup(request):
    if request.user.is_authenticated:
        return redirect('patterns:catalog')

    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"¡Registro exitoso! Bienvenido a Hilos & Patrones, {user.username}.")
            return redirect('patterns:catalog')
    else:
        form = SignUpForm()

    return render(request, 'registration/signup.html', {'form': form})

class PatternListView(ListView):
    """
    Catálogo principal de la tienda.
    Optimizado con select_related y prefetch_related para evitar consultas N+1.
    """
    model = Pattern
    template_name = 'patterns/catalog.html'
    context_object_name = 'patterns'
    paginate_by = 12

    def get_queryset(self):
        # Solo patrones activos y traemos la categoría y la variante por defecto en la misma consulta
        queryset = Pattern.objects.filter(is_active=True).select_related('category').prefetch_related(
            Prefetch('variants', queryset=PatternVariant.objects.filter(is_default=True), to_attr='default_variant')
        )
        
        # Filtro por categoría (mediante parámetro en la URL: ?category=vestidos)
        category_slug = self.request.GET.get('category')
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
            
        # Filtro por dificultad ( ?difficulty=PRINCIPIANTE )
        difficulty = self.request.GET.get('difficulty')
        if difficulty in dict(Pattern.Difficulty.choices):
            queryset = queryset.filter(difficulty=difficulty)
            
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['selected_category'] = self.request.GET.get('category', '')
        return context


class PatternDetailView(DetailView):
    """
    Vista detallada del patrón: descripción, materiales, variantes de tallas y reseñas.
    """
    model = Pattern
    template_name = 'patterns/detail.html'
    context_object_name = 'pattern'
    slug_url_kwarg = 'slug'

    def get_queryset(self):
        return Pattern.objects.filter(is_active=True).prefetch_related(
            'variants',
            'reviews__user'
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        pattern = self.object
        
        # Cálculo del promedio de calificaciones
        reviews = pattern.reviews.all()
        context['reviews'] = reviews
        context['average_rating'] = reviews.aggregate(Avg('rating'))['rating__avg'] or 0
        context['review_count'] = reviews.count()
        return context


class UserLibraryView(LoginRequiredMixin, ListView):
    """
    El 'Armario Digital' o Biblioteca del usuario.
    Muestra todas las variantes que ha comprado en pedidos pagados y sus links de descarga.
    """
    template_name = 'patterns/user_library.html'
    context_object_name = 'downloads'

    def get_queryset(self):
        return DigitalDownload.objects.filter(
            order_item__order__user=self.request.user,
            order_item__order__status=Order.Status.PAID
        ).select_related(
            'pattern_file',
            'order_item__variant__pattern'
        ).order_by('-order_item__order__created_at')


@login_required
def secure_pattern_download(request, download_id):
    """
    VISTA CRÍTICA DE SEGURIDAD:
    Procesa la descarga del archivo PDF/ZIP sin exponer la URL real del servidor.
    Verifica propiedad del pedido, fecha de expiración y contador de descargas.
    """
    # 1. Obtener el registro de descarga o dar 404 si el UUID no existe
    download_access = get_object_or_404(DigitalDownload, id=download_id)
    order = download_access.order_item.order

    # 2. Verificar que el pedido pertenece al usuario actual (o que es el email correcto en compra de invitado)
    if order.user != request.user and order.email != request.user.email:
        return HttpResponseForbidden("No tienes permiso para acceder a este archivo digital.")

    # 3. Verificar que el pedido esté oficialmente PAGADO
    if order.status != Order.Status.PAID:
        return HttpResponseForbidden("El pedido asociado no está completado.")

    # 4. Verificar si superó el límite de descargas o si expiró
    if not download_access.can_download():
        messages.error(request, "Has alcanzado el límite máximo de descargas permitidas para este archivo.")
        return redirect('user_library')

    if download_access.expires_at and timezone.now() > download_access.expires_at:
        messages.error(request, "El enlace de descarga ha expirado.")
        return redirect('user_library')

    # 5. Incrementar el contador de descargas (Usando F() para evitar condiciones de carrera)
    DigitalDownload.objects.filter(id=download_id).update(
        downloads_count=F('downloads_count') + 1,
        last_downloaded_at=timezone.now()
    )

    # 6. Servir el archivo de forma segura usando FileResponse (ideal para archivos grandes como ZIPs o A0)
    file_instance = download_access.pattern_file.file
    try:
        response = FileResponse(
            file_instance.open('rb'),
            as_attachment=True,
            filename=f"{download_access.pattern_file.file_name}.pdf" # o deducir extensión del archivo real
        )
        return response
    except FileNotFoundError:
        raise Http404("El archivo físico no se encuentra en el servidor. Contacta a soporte.")


@login_required
def add_review(request, pattern_slug):
    """
    Permite a un usuario publicar una reseña, su foto confeccionada y qué talla utilizó.
    """
    pattern = get_object_or_404(Pattern, slug=pattern_slug, is_active=True)
    
    if request.method == 'POST':
        rating = request.POST.get('rating')
        comment = request.POST.get('comment')
        size_made = request.POST.get('size_made', '')
        photo = request.FILES.get('made_garment_photo')

        # Opcional: Verificar si el usuario realmente compró el patrón antes de opinar
        has_bought = Order.objects.filter(
            user=request.user,
            status=Order.Status.PAID,
            items__variant__pattern=pattern
        ).exists()

        if not has_bought:
            messages.error(request, "Debes haber comprado este patrón para poder dejar una reseña.")
            return redirect('pattern_detail', slug=pattern.slug)

        # Crear o actualizar reseña
        Review.objects.update_or_create(
            pattern=pattern,
            user=request.user,
            defaults={
                'rating': rating,
                'comment': comment,
                'size_made': size_made,
                'made_garment_photo': photo
            }
        )
        messages.success(request, "¡Gracias! Tu reseña y fotos ayudan mucho a la comunidad de costura.")
    
    return redirect('pattern_detail', slug=pattern.slug)
