from django.db import connection, OperationalError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date

from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError

from core.models import Indicator, Observation, Series, Source


class PublicPagination(PageNumberPagination):
    page_size = 100
    page_size_query_param = "page_size"
    max_page_size = 500


class SourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Source
        fields = ("id", "name", "institution", "base_url", "licence", "terms_url", "status")


class IndicatorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Indicator
        fields = ("id", "code", "name", "category", "description", "unit", "methodology_url")


class SeriesSerializer(serializers.ModelSerializer):
    indicator_code = serializers.CharField(source="indicator.code", read_only=True)
    indicator_name = serializers.CharField(source="indicator.name", read_only=True)
    unit = serializers.CharField(source="indicator.unit", read_only=True)
    source_name = serializers.CharField(source="source.name", read_only=True)
    source_status = serializers.CharField(source="source.status", read_only=True)

    class Meta:
        model = Series
        fields = (
            "id", "country_code", "frequency", "seasonal_adjustment",
            "source_series_code", "indicator_code", "indicator_name", "unit", "source_name", "source_status",
        )


class ObservationSerializer(serializers.ModelSerializer):
    indicator_code = serializers.CharField(source="series.indicator.code", read_only=True)
    indicator_name = serializers.CharField(source="series.indicator.name", read_only=True)
    unit = serializers.CharField(source="series.indicator.unit", read_only=True)
    frequency = serializers.CharField(source="series.frequency", read_only=True)
    source_name = serializers.CharField(source="series.source.name", read_only=True)
    source_approval_status = serializers.CharField(source="series.source.status", read_only=True)

    class Meta:
        model = Observation
        fields = (
            "id", "series_id", "indicator_code", "indicator_name", "unit", "frequency",
            "period_start", "period_end", "value", "source_published_at", "retrieved_at",
            "source_url", "source_name", "source_status", "source_approval_status", "raw_payload_hash", "is_derived",
        )


def _visible_source_statuses(request):
    statuses = [Source.Status.APPROVED]
    if request.query_params.get("include_review", "").lower() == "true":
        statuses.append(Source.Status.REVIEW)
    return statuses


def _visible_series(request):
    return Series.objects.filter(
        source__status__in=_visible_source_statuses(request)
    ).select_related("indicator", "source")


def _visible_observations(request):
    return Observation.objects.filter(
        series__source__status__in=_visible_source_statuses(request)
    ).select_related("series__indicator", "series__source")


@api_view(["GET"])
@permission_classes([AllowAny])
def public_sources(request):
    queryset = Source.objects.filter(status__in=_visible_source_statuses(request)).order_by("institution", "name")
    paginator = PublicPagination()
    page = paginator.paginate_queryset(queryset, request)
    return paginator.get_paginated_response(SourceSerializer(page, many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def public_indicators(request):
    queryset = Indicator.objects.filter(
        series__source__status__in=_visible_source_statuses(request)
    ).distinct().order_by("category", "name")
    paginator = PublicPagination()
    page = paginator.paginate_queryset(queryset, request)
    return paginator.get_paginated_response(IndicatorSerializer(page, many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def public_series(request):
    queryset = _visible_series(request).order_by("indicator__category", "indicator__name", "id")
    indicator_code = request.query_params.get("indicator")
    frequency = request.query_params.get("frequency")
    if indicator_code:
        queryset = queryset.filter(indicator__code=indicator_code)
    if frequency:
        valid_frequencies = {choice[0] for choice in Series.Frequency.choices}
        if frequency not in valid_frequencies:
            raise ValidationError({"frequency": "Use D, W, M, Q or A."})
        queryset = queryset.filter(frequency=frequency)
    paginator = PublicPagination()
    page = paginator.paginate_queryset(queryset, request)
    return paginator.get_paginated_response(SeriesSerializer(page, many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def public_observations(request):
    queryset = _visible_observations(request).order_by("period_start", "series_id")
    series_id = request.query_params.get("series")
    start_text = request.query_params.get("start")
    end_text = request.query_params.get("end")
    if series_id:
        if not series_id.isdigit():
            raise ValidationError({"series": "Must be a numeric series ID."})
        queryset = queryset.filter(series_id=int(series_id))
    if start_text:
        start_date = parse_date(start_text)
        if start_date is None:
            raise ValidationError({"start": "Use YYYY-MM-DD."})
        queryset = queryset.filter(period_start__gte=start_date)
    if end_text:
        end_date = parse_date(end_text)
        if end_date is None:
            raise ValidationError({"end": "Use YYYY-MM-DD."})
        queryset = queryset.filter(period_end__lte=end_date)
    paginator = PublicPagination()
    page = paginator.paginate_queryset(queryset, request)
    return paginator.get_paginated_response(ObservationSerializer(page, many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def latest_observation(request, series_id):
    series = get_object_or_404(_visible_series(request), pk=series_id)
    observation = _visible_observations(request).filter(series=series).order_by("-period_end", "-pk").first()
    return Response({
        "series": SeriesSerializer(series).data,
        "observation": ObservationSerializer(observation).data if observation else None,
    })


def health(request):
    try:
        connection.ensure_connection()
    except OperationalError:
        return JsonResponse(
            {
                "status": "unhealthy",
                "service": "meid-api",
                "database": "unavailable",
                "timestamp": timezone.now().isoformat(),
            },
            status=503,
        )

    return JsonResponse(
        {
            "status": "ok",
            "service": "meid-api",
            "database": "connected",
            "timestamp": timezone.now().isoformat(),
        }
    )
