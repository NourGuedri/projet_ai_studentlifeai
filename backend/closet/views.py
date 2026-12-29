from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from . import classifier, outfit
from .ml import labels
from .models import ClothingItem
from .serializers import AnalyzeSerializer, ClothingItemSerializer
from .weather import WeatherError, get_weather

DEFAULT_CITY = "Tunis"


def _coordinates(params):
    """(lat, lon) arrondis à 3 décimales, None si absents ; lève ValueError si invalides ou incomplets."""
    lat, lon = params.get("lat"), params.get("lon")
    if lat is None and lon is None:
        return None
    if lat is None or lon is None:
        raise ValueError("Les coordonnées doivent comporter une latitude ET une longitude.")
    try:
        lat, lon = float(lat), float(lon)
    except ValueError:
        raise ValueError("Coordonnées invalides.") from None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):      # écarte aussi NaN et l'infini
        raise ValueError("Coordonnées hors limites.")
    return round(lat, 3), round(lon, 3)


class ClothingItemViewSet(viewsets.ModelViewSet):
    """Garde-robe de l'étudiant connecté. L'IA propose, l'étudiant valide et peut corriger."""

    serializer_class = ClothingItemSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        qs = ClothingItem.objects.filter(owner=self.request.user)
        category = self.request.query_params.get("category")
        return qs.filter(category=category) if category else qs

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def perform_destroy(self, instance):
        instance.image.delete(save=False)
        instance.delete()

    @action(detail=False, methods=["get"])
    def options(self, request):
        """Listes de choix pour les formulaires (types par catégorie, couleurs, styles)."""
        return Response({
            "categories": [{"value": v, "label": l} for v, l in labels.CATEGORIES],
            "types": labels.TYPES_BY_CATEGORY,
            "colors": labels.COLORS,
            "styles": labels.STYLES,
        })

    @action(detail=False, methods=["post"])
    def analyze(self, request):
        """Détecte type / couleur / style d'une photo SANS rien enregistrer (US 37)."""
        ser = AnalyzeSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            result = classifier.analyze(ser.validated_data["image"])
        except classifier.ClassifierUnavailable as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(result)

    @action(detail=False, methods=["get"])
    def outfit(self, request):
        """Tenue du jour (US 38). ?city=Tunis | ?lat=36.8&lon=10.18  &style=Casual  &seed=42  &relaxed=1

        La position peut venir d'un nom de ville ou de coordonnées (GPS, carte) ; les coordonnées ne sont jamais
        enregistrées. `relaxed=1` autorise des pièces d'un autre style que celui demandé."""
        style = request.query_params.get("style") or None
        if style and style not in labels.STYLES:
            return Response({"detail": "Style inconnu."}, status=400)
        try:
            coordinates = _coordinates(request.query_params)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)
        try:
            if coordinates:
                weather = get_weather(None, lat=coordinates[0], lon=coordinates[1])
            else:
                profile = getattr(request.user, "profile", None)
                city = (request.query_params.get("city") or getattr(profile, "city", "") or DEFAULT_CITY).strip()
                weather = get_weather(city)
        except WeatherError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        relaxed = request.query_params.get("relaxed") in ("1", "true")
        result = outfit.recommend(list(self.get_queryset()), weather, style, request.query_params.get("seed"),
                                  strict=not relaxed)
        return Response({
            "weather": weather,
            "items": self.get_serializer(result["items"], many=True).data,
            "advice": result["advice"],
            "missing": result["missing"],
            "style": style,
            "strict": bool(style) and not relaxed,
            "style_gaps": result["style_gaps"],     # catégories où le style demandé n'a aucune pièce
            "generated": True,   # suggestion automatique, clairement identifiée (exigence 8.5)
        })