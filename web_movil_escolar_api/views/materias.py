from rest_framework import permissions, generics, status
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.db import transaction
import json

from web_movil_escolar_api.models import Materias, Maestros
from web_movil_escolar_api.serializers import MateriaSerializer


class MateriasAll(generics.CreateAPIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request, *args, **kwargs):
        materias = Materias.objects.all().order_by("id")
        lista = MateriaSerializer(materias, many=True).data

        for materia in lista:
            if isinstance(materia, dict) and "dias_json" in materia:
                try:
                    materia["dias_json"] = json.loads(materia["dias_json"])
                except:
                    materia["dias_json"] = []

        return Response(lista, status=200)


class MateriasView(generics.CreateAPIView):

    def get_permissions(self):
        if self.request.method in ['GET', 'PUT', 'DELETE']:
            return [permissions.IsAuthenticated()]
        return []

    def get(self, request, *args, **kwargs):
        id_materia = request.GET.get("id")
        materia = get_object_or_404(Materias, id=id_materia)
        data = MateriaSerializer(materia).data

        try:
            data["dias_json"] = json.loads(data["dias_json"])
        except:
            data["dias_json"] = []

        return Response(data, status=200)

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        if Materias.objects.filter(nrc=request.data["nrc"]).exists():
            return Response({"message": "El NRC ya está registrado"}, status=400)

        profesor = None
        if "profesor_asignado" in request.data:
            profesor = get_object_or_404(Maestros, id=request.data["profesor_asignado"])

        materia = Materias.objects.create(
            nrc=request.data["nrc"],
            nombre=request.data["nombre"],
            seccion=request.data["seccion"],
            dias_json=json.dumps(request.data["dias_json"]),
            hora_inicio=request.data["hora_inicio"],
            hora_fin=request.data["hora_fin"],
            salon=request.data["salon"],
            programa_educativo=request.data["programa_educativo"],
            profesor_asignado=profesor,
            creditos=request.data["creditos"]
        )

        return Response({"materia_created_id": materia.id}, status=201)

    @transaction.atomic
    def put(self, request, *args, **kwargs):
        materia = get_object_or_404(Materias, id=request.data["id"])

        profesor = None
        if "profesor_asignado" in request.data:
            profesor = get_object_or_404(Maestros, id=request.data["profesor_asignado"])

        materia.nrc = request.data["nrc"]
        materia.nombre = request.data["nombre"]
        materia.seccion = request.data["seccion"]
        materia.dias_json = json.dumps(request.data["dias_json"])
        materia.hora_inicio = request.data["hora_inicio"]
        materia.hora_fin = request.data["hora_fin"]
        materia.salon = request.data["salon"]
        materia.programa_educativo = request.data["programa_educativo"]
        materia.profesor_asignado = profesor
        materia.creditos = request.data["creditos"]
        materia.save()

        return Response({"message": "Materia actualizada correctamente"}, status=200)

    @transaction.atomic
    def delete(self, request, *args, **kwargs):
        materia = get_object_or_404(Materias, id=request.GET.get("id"))
        materia.delete()
        return Response({"message": "Materia eliminada"}, status=200)
